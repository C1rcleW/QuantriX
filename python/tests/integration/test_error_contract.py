"""Contract tests for API error handling and exposure (Stage 0.5)."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from quantrix.dag.tracker import get_tracker, reset_tracker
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
    reset_tracker()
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
    methods = [node.method for node in get_tracker().dag.nodes.values()]
    assert "independent_ttest" not in methods
    reset_tracker()


def test_successful_execute_includes_safety_report():
    reset_tracker()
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
    analysis_nodes = [
        node
        for node in get_tracker().dag.nodes.values()
        if node.kind.value == "analysis"
    ]
    assert len(analysis_nodes) == 1
    reset_tracker()


def test_null_group_does_not_block_ttest():
    reset_tracker()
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
    reset_tracker()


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
    reset_tracker()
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
    reset_tracker()
