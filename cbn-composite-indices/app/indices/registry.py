"""Runtime index definitions and variables, sourced from PostgreSQL.

``configs.py`` remains the immutable reference snapshot used to seed the
registry and to bootstrap test databases. Everything the application renders
or computes at runtime goes through this module, so edits to the database are
picked up on the next request or Celery task without a code change.
"""

from __future__ import annotations

from sqlalchemy import func, select

from app.extensions import db
from app.indices.configs import (
    INDICES,
    INDEX_ORDER,
    Indicator,
    IndexConfig,
    get_config as get_reference_config,
)
from app.models import IndexDefinition, IndexVariable


def _config_from_rows(definition: IndexDefinition, variables: list[IndexVariable]) -> IndexConfig:
    ordered = sorted(variables, key=lambda v: (v.position, v.id or 0))
    meta = {
        variable.code: Indicator(
            code=variable.code,
            label=variable.label,
            pillar=variable.pillar,
            polarity=variable.polarity,
            source=variable.source,
        )
        for variable in ordered
    }
    return IndexConfig(
        code=definition.code,
        name=definition.name,
        kind=definition.kind,
        description=definition.description,
        columns=[variable.code for variable in ordered],
        meta=meta,
        period_col=definition.period_col,
    )


def load_config(index_type: str) -> IndexConfig:
    """Return an index configuration from the database, or raise ``KeyError``."""
    code = index_type.strip().upper()
    definition = db.session.get(IndexDefinition, code)
    if definition is None:
        return get_reference_config(code)

    variables = db.session.scalars(
        select(IndexVariable)
        .filter_by(index_code=code, is_active=True)
        .order_by(IndexVariable.position, IndexVariable.id)
    ).all()
    if not variables:
        return get_reference_config(code)
    return _config_from_rows(definition, variables)


def all_configs() -> list[IndexConfig]:
    """Return every index definition in display order."""
    definitions = db.session.scalars(
        select(IndexDefinition).order_by(IndexDefinition.display_order, IndexDefinition.code)
    ).all()
    if not definitions:
        return [INDICES[code] for code in INDEX_ORDER]
    return [load_config(definition.code) for definition in definitions]


def known_codes() -> set[str]:
    codes = set(db.session.scalars(select(IndexDefinition.code)).all())
    return codes or set(INDICES)


def seed_registry() -> bool:
    """Populate an empty registry from the reference snapshot.

    Returns ``True`` when rows were inserted. Production databases are seeded
    by Alembic; this helper is for fresh test databases and local recovery.
    """
    count = db.session.scalar(select(func.count()).select_from(IndexDefinition))
    if count:
        return False

    for order, code in enumerate(INDEX_ORDER):
        reference = INDICES[code]
        db.session.add(
            IndexDefinition(
                code=code,
                name=reference.name,
                kind=reference.kind,
                description=reference.description,
                period_col=reference.period_col,
                display_order=order,
            )
        )
        for position, variable_code in enumerate(reference.columns):
            variable = reference.meta[variable_code]
            db.session.add(
                IndexVariable(
                    index_code=code,
                    code=variable_code,
                    label=variable.label,
                    pillar=variable.pillar,
                    polarity=variable.polarity,
                    source=variable.source,
                    position=position,
                    is_active=True,
                )
            )
    db.session.commit()
    return True
