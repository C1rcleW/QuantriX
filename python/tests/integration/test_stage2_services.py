"""Stage 2 integration tests: session state, services, report and export scoping."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from quantrix.server.app import app, create_app


def _client() -> TestClient:
    return TestClient(app)


def _import(client: TestClient, name: str, content: bytes) -> str:
    r = client.post(
        "/api/data/import",
        files={"file": (name, io.BytesIO(content), "text/csv")},
    )
    assert r.status_code == 200, r.text
    return r.json()["dataset_id"]


def test_sessions_are_isolated_between_app_instances():
    client_a = TestClient(create_app())
    client_b = TestClient(create_app())

    did = _import(client_a, "only_a.csv", b"x\n1\n2\n3\n4\n")
    assert client_a.get(f"/api/data/{did}").status_code == 200
    assert client_b.get(f"/api/data/{did}").status_code == 404

    nodes_a = client_a.get("/api/dag").json()["nodes"]
    nodes_b = client_b.get("/api/dag").json()["nodes"]
    assert len(nodes_a) == 1
    assert nodes_b == []


def test_report_escapes_html_and_markdown_tables():
    client = _client()
    csv = (
        b"label,score\n"
        b"<b>x</b>,1\n"
        b"a|b,2\n"
        b"<b>x</b>,3\n"
    )
    did = _import(client, "escape.csv", csv)
    r = client.post(
        "/api/report/generate",
        json={
            "title": "Escaping",
            "dataset_id": did,
            "method_name": "frequencies",
            "dependent": "label",
            "independents": [],
        },
    )
    assert r.status_code == 200, r.text
    payload = r.json()
    assert "<b>x</b>" not in payload["html"]
    assert "&lt;b&gt;x&lt;/b&gt;" in payload["html"]
    assert "a\\|b" in payload["markdown"]
    assert "| a|b |" not in payload["markdown"]


def test_dag_export_scoped_by_dataset_id():
    client = _client()
    did_a = _import(client, "a.csv", b"x\n1\n2\n3\n4\n")
    ra = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did_a,
            "method_name": "descriptives",
            "dependent": "x",
            "independents": [],
        },
    )
    assert ra.status_code == 200, ra.text

    did_b = _import(client, "b.csv", b"cat\np\np\nq\nq\np\nq\n")
    rb = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did_b,
            "method_name": "frequencies",
            "dependent": "cat",
            "independents": [],
        },
    )
    assert rb.status_code == 200, rb.text

    code_a = client.post(
        "/api/dag/export",
        json={"language": "python", "dataset_name": "a", "dataset_id": did_a},
    ).json()["code"]
    assert "# descriptives:" in code_a
    assert "# frequencies:" not in code_a
    assert "a.csv" in code_a
    assert "b.csv" not in code_a

    code_b = client.post(
        "/api/dag/export",
        json={"language": "python", "dataset_name": "b", "dataset_id": did_b},
    ).json()["code"]
    assert "# frequencies:" in code_b
    assert "# descriptives:" not in code_b
    assert "b.csv" in code_b
    assert "a.csv" not in code_b

    missing = client.post(
        "/api/dag/export",
        json={"language": "python", "dataset_id": "999"},
    )
    assert missing.status_code == 404


def test_unknown_method_returns_422():
    client = _client()
    did = _import(client, "unknown.csv", b"x\n1\n2\n3\n4\n")
    r = client.post(
        "/api/analysis/execute",
        json={
            "dataset_id": did,
            "method_name": "not_a_method",
            "dependent": "x",
            "independents": [],
        },
    )
    assert r.status_code == 422
    assert "Unknown method" in r.json()["detail"]
