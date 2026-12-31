"""Contract tests for API error handling and exposure (Stage 0.5)."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from quantrix.server.app import app


def _client() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def _import(client: TestClient, name: str, content: bytes) -> str:
    r = client.post(
        "/api/data/import",
        files={"file": (name, io.BytesIO(content), "text/csv")},
    )
    assert r.status_code == 200, r.text
    return r.json()["dataset_id"]


def test_method_error_returns_422_and_does_not_record_dag():
    client = _client()
    did = _import(
        client,
        "three_groups.csv",
        b"score,group\n1,A\n2,A\n3,A\n4,B\n5,B\n6,B\n7,C\n8,C\n9,C\n",
    )
    r = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did,
            "method_name": "independent_ttest",
            "dependent": "score",
            "independents": ["group"],
        },
    )
    assert r.status_code == 422
    assert "Need exactly 2 groups" in r.json()["detail"]
    dag = client.get("/api/dag").json()
    methods = [node["method"] for node in dag["nodes"]]
    assert "independent_ttest" not in methods


def test_successful_execute_includes_safety_report():
    client = _client()
    did = _import(
        client,
        "two_groups.csv",
        b"score,group\n1,A\n2,A\n3,A\n4,A\n5,B\n6,B\n7,B\n8,B\n",
    )
    r = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did,
            "method_name": "independent_ttest",
            "dependent": "score",
            "independents": ["group"],
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["errors"] == []
    assert body["safety_report"]["method_name"] == "independent_ttest"
    dag = client.get("/api/dag").json()
    analysis_nodes = [node for node in dag["nodes"] if node["kind"] == "analysis"]
    assert len(analysis_nodes) == 1


def test_null_group_does_not_block_ttest():
    client = _client()
    did = _import(
        client,
        "null_group.csv",
        b"score,group\n1,A\n2,A\n3,A\n4,A\n5,B\n6,B\n7,B\n8,B\n9,\n",
    )
    r = client.post(
        "/api/safety/check",
        json={
            "dataset_id": did,
            "method_name": "independent_ttest",
            "dependent": "score",
            "independents": ["group"],
        },
    )
    assert r.status_code == 200
    assert r.json()["has_errors"] is False


def test_safety_check_unknown_variable_returns_422():
    client = _client()
    did = _import(client, "small.csv", b"score\n1\n2\n3\n")
    r = client.post(
        "/api/safety/check",
        json={
            "dataset_id": did,
            "method_name": "descriptives",
            "dependent": "missing_var",
            "independents": [],
        },
    )
    assert r.status_code == 422


def test_upload_size_limit_returns_413(monkeypatch):
    import quantrix.server.routes.data as data_routes

    monkeypatch.setattr(data_routes, "MAX_UPLOAD_BYTES", 8)
    client = _client()
    r = client.post(
        "/api/data/import",
        files={"file": ("big.csv", io.BytesIO(b"a,b\n1,2\n3,4\n"), "text/csv")},
    )
    assert r.status_code == 413


def test_upload_parse_error_does_not_leak_internals():
    client = _client()
    r = client.post(
        "/api/data/import",
        files={
            "file": (
                "secret-notes.sav",
                io.BytesIO(b"not a sav file"),
                "application/octet-stream",
            )
        },
    )
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert detail == "Failed to parse the uploaded file. Check the file format and contents."
    assert "secret-notes" not in detail


def test_cors_allows_local_dev_origin_only():
    client = _client()
    allowed = client.get(
        "/api/health", headers={"Origin": "http://127.0.0.1:5173"}
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    denied = client.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in denied.headers


def test_plan_structured_unknown_variable_returns_422():
    client = _client()
    did = _import(client, "plan.csv", b"score,group\n1,A\n2,B\n3,A\n4,B\n")
    r = client.post(
        "/api/analysis/plan-structured",
        json={
            "dataset_id": did,
            "goal": "compare_groups",
            "dependent": "no_such_variable",
            "independents": [],
        },
    )
    assert r.status_code == 422


def test_dag_export_accepts_spss_alias():
    client = _client()
    did = _import(client, "desc.csv", b"x\n1\n2\n3\n4\n")
    executed = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did,
            "method_name": "descriptives",
            "dependent": "x",
            "independents": [],
        },
    )
    assert executed.status_code == 200
    for language in ("syntax", "spss"):
        r = client.post("/api/dag/export", json={"language": language, "dataset_name": "desc"})
        assert r.status_code == 200
        assert "DESCRIPTIVES" in r.json()["code"]
    bad = client.post("/api/dag/export", json={"language": "nope", "dataset_name": "desc"})
    assert bad.status_code == 400


def test_internal_analysis_error_returns_500(monkeypatch):
    from quantrix.app.services import analysis_service

    def fake_execute(*args, **kwargs):
        return {"errors": ["secret internal detail"], "internal_error": True}

    monkeypatch.setattr(analysis_service, "execute_analysis", fake_execute)
    client = _client()
    did = _import(
        client,
        "internal.csv",
        b"score,group\n1,A\n2,A\n3,A\n4,A\n5,B\n6,B\n7,B\n8,B\n",
    )
    r = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did,
            "method_name": "independent_ttest",
            "dependent": "score",
            "independents": ["group"],
        },
    )
    assert r.status_code == 500
    assert r.json()["detail"] == "Analysis failed due to an internal error."
    assert "secret" not in r.json()["detail"]


def test_report_blocked_by_safety_returns_409():
    client = _client()
    did = _import(
        client,
        "blocked.csv",
        b"score,group\n1,A\n2,B\n3,B\n4,B\n5,B\n",
    )
    r = client.post(
        "/api/report/generate",
        json={
            "dataset_id": did,
            "method_name": "independent_ttest",
            "dependent": "score",
            "independents": ["group"],
        },
    )
    assert r.status_code == 409
    assert "safety" in r.json()["detail"].lower()
