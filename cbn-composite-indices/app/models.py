from flask_login import UserMixin
from sqlalchemy import Boolean, CheckConstraint, ForeignKeyConstraint, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False, unique=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    index_runs = db.relationship(
        "IndexRun",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class IndexRun(db.Model):
    __tablename__ = "index_runs"
    __table_args__ = (
        CheckConstraint(
            "index_type IN ('BCI', 'CCI', 'HFCI', 'IPI', 'LMCI')",
            name="ck_index_runs_index_type",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed')",
            name="ck_index_runs_status",
        ),
        Index("ix_index_runs_user_id", "user_id"),
        Index("ix_index_runs_status", "status"),
        Index("ix_index_runs_created_at", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", name="fk_index_runs_user_id_users", ondelete="CASCADE"),
        nullable=False,
    )
    index_type = db.Column(db.String(8), nullable=False)
    status = db.Column(db.String(16), nullable=False, server_default="queued")
    original_filename = db.Column(db.String(255), nullable=False)
    upload_key = db.Column(db.String(255), nullable=False, unique=True)
    result_key = db.Column(db.String(255), nullable=True, unique=True)
    result_metadata = db.Column(db.JSON().with_variant(JSONB, "postgresql"), nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    started_at = db.Column(db.DateTime(timezone=True), nullable=True)
    finished_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="index_runs")


class IndexDefinition(db.Model):
    """An index and its display metadata, stored in the database."""

    __tablename__ = "index_definitions"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('quarterly', 'household')",
            name="ck_index_definitions_kind",
        ),
        Index("ix_index_definitions_display_order", "display_order"),
    )

    code = db.Column(db.String(8), primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    kind = db.Column(db.String(16), nullable=False)
    description = db.Column(db.Text, nullable=False)
    period_col = db.Column(db.String(64), nullable=True)
    display_order = db.Column(db.Integer, nullable=False, default=0)

    variables = db.relationship(
        "IndexVariable",
        back_populates="definition",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="IndexVariable.position",
    )


class IndexVariable(db.Model):
    """One indicator/variable belonging to an index definition."""

    __tablename__ = "index_variables"
    __table_args__ = (
        CheckConstraint("polarity IN (-1, 1)", name="ck_index_variables_polarity"),
        ForeignKeyConstraint(
            ["index_code"],
            ["index_definitions.code"],
            name="fk_index_variables_index_code",
            ondelete="CASCADE",
        ),
        UniqueConstraint("index_code", "code", name="uq_index_variables_index_code_code"),
        Index("ix_index_variables_index_code_position", "index_code", "position"),
    )

    id = db.Column(db.Integer, primary_key=True)
    index_code = db.Column(db.String(8), nullable=False)
    code = db.Column(db.String(16), nullable=False)
    label = db.Column(db.String(255), nullable=False)
    pillar = db.Column(db.String(120), nullable=False)
    polarity = db.Column(db.Integer, nullable=False)
    source = db.Column(db.String(80), nullable=True)
    position = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(Boolean, nullable=False, default=True)

    definition = db.relationship("IndexDefinition", back_populates="variables")
