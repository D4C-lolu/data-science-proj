"""View models for the results page.

The page promotes one index — the method recommended by the run's decision
summary — and keeps every table behind an explicit reveal control. Older saved
results (written before ``hero`` was part of the contract) are still supported
by inferring the headline from the decision-summary table.
"""

from __future__ import annotations


def _find_chart(sections, key):
    return next(
        (section for section in sections if section.get("key") == key and section.get("kind") == "chart"),
        None,
    )


def _find_table(sections, key):
    return next(
        (section for section in sections if section.get("key") == key and section.get("kind") == "table"),
        None,
    )


def _headline_weights(sections, method):
    """Weights used by the headline method, as ``{id, label, pillar, weight}`` rows.

    The weights table stores one column per method — including every
    alternative — so this filters the rows down to the method that actually
    produced the headline index. Pillars come from the same rows, so the
    display stays faithful to the run.
    """
    if not method:
        return {}
    table = _find_table(sections, "weights")
    if table is None or method not in (table.get("columns") or []):
        return {}

    pillar_by_id = {}
    indicators = _find_table(sections, "indicators")
    if indicators and "pillar" in (indicators.get("columns") or []):
        pillar_by_id = {row.get("id"): row.get("pillar") for row in indicators.get("rows", [])}

    rows = []
    for row in table.get("rows", []):
        value = row.get(method)
        if value is None:
            continue
        rows.append(
            {
                "id": row.get("id"),
                "label": row.get("label"),
                "pillar": pillar_by_id.get(row.get("id")),
                "weight": value,
            }
        )
    if not rows:
        return {}
    return {"method": method, "rows": rows}


def _series_hero(chart, method, reason):
    series = chart.get("series") or {}
    if method not in series:
        return {}
    values = series[method]
    x_values = chart.get("x") or []
    last = values[-1] if values else None
    previous = values[-2] if len(values) > 1 else None
    change = None
    try:
        if last is not None and previous is not None:
            change = round(float(last) - float(previous), 2)
    except (TypeError, ValueError):
        change = None
    return {
        "method": method,
        "period": str(x_values[-1]) if x_values else None,
        "value": last,
        "change": change,
        "reason": reason,
    }


def _infer_hero(result, chart):
    """Derive a headline from a legacy result that has no ``hero`` field."""
    if chart is None:
        return {}
    names = list((chart.get("series") or {}).keys())
    if not names:
        return {}

    suggestion = ""
    decision = next(
        (section for section in result.get("sections", []) if section.get("key") == "decision_summary"),
        None,
    )
    if decision:
        for row in decision.get("rows", []):
            if row.get("item") == "Suggested weighting":
                suggestion = str(row.get("result") or "")
                break

    method = next((name for name in names if name and name in suggestion), None)
    if method is None and "Hybrid PCA-FA" in names:
        method = "Hybrid PCA-FA"
    if method is None:
        method = names[0]
    return _series_hero(chart, method, suggestion)


def build_result_view(result):
    """Return the hero, trend chart, secondary charts and hidden tables."""
    sections = result.get("sections") or []
    trend_section = _find_chart(sections, "index_series")

    hero = dict(result.get("hero") or {})
    if trend_section is not None:
        if not hero:
            hero = _infer_hero(result, trend_section)
        method = hero.get("method")
        if method not in (trend_section.get("series") or {}):
            names = list((trend_section.get("series") or {}).keys())
            if names:
                hero = _series_hero(trend_section, names[0], hero.get("reason", ""))

    trend = None
    if trend_section is not None and hero.get("method"):
        values = trend_section["series"][hero["method"]]
        trend = {
            "x": trend_section.get("x", []),
            "values": values,
            "y_title": "Index",
            "method": hero["method"],
        }

    secondary_charts = [
        section
        for section in sections
        if section.get("kind") == "chart" and section is not trend_section
    ]
    tables = [section for section in sections if section.get("kind") == "table"]

    return {
        "hero": hero,
        "trend": trend,
        "charts": secondary_charts,
        "tables": tables,
        "meta": result.get("meta") or {},
        "headline_weights": _headline_weights(sections, hero.get("method")),
    }
