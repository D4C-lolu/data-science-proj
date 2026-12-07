import io
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.extensions import db
from app.indices.calculators import HYBRID_METHOD, _recommend_method, compute
from app.indices.configs import INDICES
from app.indices.registry import load_config
from app.models import IndexDefinition, IndexRun, IndexVariable


def _login(client):
    client.post(
        "/auth/signup",
        data={
            "email": "test@example.com",
            "username": "testuser",
            "password": "secure-password-1",
            "confirm_password": "secure-password-1",
        },
    )


def _bci_csv():
    """Return a minimal BCI-shaped CSV as bytes (non-singular correlations)."""
    cols = list(INDICES["BCI"].columns)
    rng = pd.RangeIndex(8)
    data = {}
    for i, c in enumerate(cols):
        data[c] = (rng * (i + 1) + rng ** 2 * 0.1 + (i % 3)).astype(float)
    data["Quarter"] = ["2023Q1", "2023Q2", "2023Q3", "2023Q4", "2024Q1", "2024Q2", "2024Q3", "2024Q4"]
    df = pd.DataFrame(data)
    buffer = io.BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    return buffer.read()


def test_upload_requires_login(client):
    response = client.get("/indices/upload")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]

    response = client.post(
        "/indices/upload",
        data={"index_type": "BCI"},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_upload_creates_run_and_redirects(client, app):
    _login(client)
    response = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert response.status_code == 302
    run_id = response.headers["Location"].rstrip("/").split("/")[-1]
    assert run_id.isdigit()

    with app.app_context():
        run = db.session.get(IndexRun, int(run_id))
        assert run is not None
        assert run.index_type == "BCI"
        assert run.user.username == "testuser"
        assert run.status == "succeeded"
        assert run.result_key is not None


def test_upload_rejects_invalid_extension(client):
    _login(client)
    response = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(b"not a csv"), "data.txt"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "/indices/upload" in response.headers["Location"]


def test_upload_missing_columns_fails_gracefully(client, app):
    _login(client)
    bad_csv = "Quarter,SomeOtherColumn\n2023Q1,1.0\n2023Q2,2.0\n"
    response = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(bad_csv.encode()), "bad.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert response.status_code == 302
    run_id = response.headers["Location"].rstrip("/").split("/")[-1]

    with app.app_context():
        run = db.session.get(IndexRun, int(run_id))
        assert run.status == "failed"
        assert run.error_message is not None
        assert "column" in run.error_message.lower() or "key" in run.error_message.lower()


def test_runs_fragment_htmx(client):
    _login(client)
    client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
    )
    response = client.get(
        "/indices/runs/fragment",
        headers={"HX-Request": "true"},
    )
    assert response.status_code == 200
    assert b"BCI" in response.data
    assert b"Succeeded" in response.data


def test_run_detail_renders(client):
    _login(client)
    upload_resp = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    run_id = upload_resp.headers["Location"].rstrip("/").split("/")[-1]

    response = client.get(f"/indices/{run_id}")
    assert response.status_code == 200
    assert b"Business Confidence Index" in response.data


def test_run_status_json(client):
    _login(client)
    upload_resp = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    run_id = upload_resp.headers["Location"].rstrip("/").split("/")[-1]

    response = client.get(f"/indices/{run_id}/status")
    assert response.status_code == 200
    assert response.json["status"] == "succeeded"
    assert response.json["id"] == int(run_id)


@pytest.mark.parametrize("fmt", ["csv", "xlsx", "json"])
def test_download_formats(client, fmt):
    _login(client)
    upload_resp = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    run_id = upload_resp.headers["Location"].rstrip("/").split("/")[-1]

    response = client.get(f"/indices/{run_id}/download/{fmt}")
    assert response.status_code == 200
    assert response.content_length is not None
    if fmt == "xlsx":
        assert response.data[:2] == b"PK"


def test_template_download_requires_login(client):
    response = client.get("/indices/template/BCI?fmt=csv")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_upload_page_offers_template_links(client):
    _login(client)
    response = client.get("/indices/upload")
    assert response.status_code == 200
    assert b"/indices/template/BCI?fmt=csv" in response.data
    assert b"/indices/template/BCI?fmt=xlsx" in response.data
    assert b"Need a starting file?" in response.data


@pytest.mark.parametrize("code", list(INDICES))
def test_csv_template_headers(client, code):
    _login(client)
    config = INDICES[code]
    if config.kind == "household":
        expected = ["hh_id", *config.columns, "round", "w"]
    else:
        expected = [config.period_col, *config.columns, "REF"]

    response = client.get(f"/indices/template/{code}?fmt=csv")
    assert response.status_code == 200
    header = response.get_data(as_text=True).splitlines()[0].split(",")
    assert header == expected


def test_excel_template_headers(client):
    _login(client)
    response = client.get("/indices/template/LMCI?fmt=xlsx")
    assert response.status_code == 200
    workbook = load_workbook(io.BytesIO(response.data), read_only=True)
    sheet = workbook.active
    assert [cell.value for cell in sheet[1]] == ["Quarter", *INDICES["LMCI"].columns, "REF"]


def test_template_rejects_unknown_index_and_format(client):
    _login(client)
    assert client.get("/indices/template/NOPE").status_code == 404
    assert client.get("/indices/template/BCI?fmt=pdf").status_code == 404


def test_calculator_result_contract():
    config = INDICES["BCI"]
    cols = list(config.columns)
    rng = pd.RangeIndex(8)
    data = {c: (rng * (i + 1) + rng ** 2 * 0.1 + (i % 3)).astype(float) for i, c in enumerate(cols)}
    data["Quarter"] = ["2023Q1", "2023Q2", "2023Q3", "2023Q4", "2024Q1", "2024Q2", "2024Q3", "2024Q4"]
    df = pd.DataFrame(data)
    result = compute(config, df)

    assert result["index_type"] == "BCI"
    assert result["kind"] == "quarterly"
    assert "meta" in result
    assert "sections" in result
    keys = {s["key"] for s in result["sections"]}
    assert {"indicators", "weights", "pillar_totals", "index_series", "decision_summary"} <= keys


def test_calculator_missing_columns_raises():
    config = INDICES["BCI"]
    df = pd.DataFrame({"Quarter": ["2023Q1", "2023Q2"], "wrong": [1.0, 2.0]})
    with pytest.raises(KeyError):
        compute(config, df)


def test_registry_reads_variables_from_database(app):
    with app.app_context():
        config = load_config("LMCI")
        assert config.columns == INDICES["LMCI"].columns

        variable = db.session.scalars(
            select(IndexVariable).filter_by(index_code="LMCI", code="A1")
        ).one()
        variable.label = "Registry-edited label"
        db.session.commit()

        assert load_config("LMCI").meta["A1"].label == "Registry-edited label"
        assert INDICES["LMCI"].meta["A1"].label != "Registry-edited label"


def test_registry_falls_back_without_rows(app):
    with app.app_context():
        db.session.query(IndexVariable).delete()
        db.session.query(IndexDefinition).delete()
        db.session.commit()
        assert load_config("BCI").columns == INDICES["BCI"].columns


def _method_test_series():
    return pd.DataFrame(
        {
            "Equal (single level)": [100, 101, 99, 102, 100],
            "Equal (two level)": [100, 98, 106, 97, 101],
            HYBRID_METHOD: [100, 94, 108, 96, 103],
        }
    )


def test_recommendation_prefers_hybrid_when_structure_is_sound():
    method, reason = _recommend_method(
        {"kmo": 0.82, "bartlett_p": 0.001}, _method_test_series()
    )
    assert method == HYBRID_METHOD
    assert "factor structure" in reason


def test_recommendation_falls_back_to_equal_when_kmo_is_weak():
    method, reason = _recommend_method(
        {"kmo": 0.42, "bartlett_p": 0.001}, _method_test_series()
    )
    assert method == "Equal (two level)"
    assert "KMO" in reason


def test_result_contract_has_one_headline_value():
    config = INDICES["BCI"]
    cols = list(config.columns)
    rng = pd.RangeIndex(8)
    data = {c: (rng * (i + 1) + rng ** 2 * 0.1 + (i % 3)).astype(float) for i, c in enumerate(cols)}
    data["Quarter"] = ["2023Q1", "2023Q2", "2023Q3", "2023Q4", "2024Q1", "2024Q2", "2024Q3", "2024Q4"]
    result = compute(config, pd.DataFrame(data))

    assert result["recommended_method"] in result["hero"]["method"]
    assert result["hero"]["value"] is not None
    assert result["hero"]["period"] == "2024Q4"

    decision = next(s for s in result["sections"] if s["key"] == "decision_summary")
    suggestion = next(row for row in decision["rows"] if row["item"] == "Suggested weighting")
    assert result["recommended_method"] in suggestion["result"]


def test_detail_page_shows_hero_and_hides_diagnostics(client):
    _login(client)
    upload_resp = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    run_id = upload_resp.headers["Location"].rstrip("/").split("/")[-1]

    html = client.get(f"/indices/{run_id}").get_data(as_text=True)
    assert "Headline index · BCI" in html
    assert 'id="chart-trend"' in html
    assert "Show detailed results" in html
    assert 'id="details-panel" class="mt-5 hidden' in html
    assert "Correlation matrix" in html


def test_detail_page_shows_headline_weights_and_chart_downloads(client):
    _login(client)
    upload_resp = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    run_id = upload_resp.headers["Location"].rstrip("/").split("/")[-1]

    result = client.get(f"/indices/{run_id}").get_data(as_text=True)

    # Weights card for the headline method, placed after Cronbach's alpha.
    assert "Weights used ·" in result
    assert "Business Confidence Index" in result
    alpha_pos = result.find("Cronbach's alpha by pillar")
    weights_pos = result.find("Weights used ·")
    assert alpha_pos != -1 and weights_pos != -1 and alpha_pos < weights_pos

    # Chart title, axis labels and the chart-only download link.
    assert "trend)" in result
    assert "yaxis: { title: \"Index\"" in result
    assert "type: 'category'" in result
    assert f"/indices/{run_id}/download/trend" in result


def test_trend_download_returns_period_and_index(client, app):
    _login(client)
    upload_resp = client.post(
        "/indices/upload",
        data={
            "index_type": "BCI",
            "dataset": (io.BytesIO(_bci_csv()), "bci.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    run_id = upload_resp.headers["Location"].rstrip("/").split("/")[-1]

    response = client.get(f"/indices/{run_id}/download/trend")
    assert response.status_code == 200
    text = response.get_data(as_text=True)
    lines = text.strip().splitlines()
    assert lines[0] == "period,index"
    assert lines[1].split(",")[0] == "2023Q1"
    assert len(lines) == 9  # header + 8 quarters
    assert f"bci_{run_id}_trend.csv" in response.headers["Content-Disposition"]