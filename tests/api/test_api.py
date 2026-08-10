"""Testes da API REST (inbound adapter) — endpoints da spec, seção 6.

Usa TestClient (local, sem rede) e a wiring GRATUITA (parser COBOL + heurística).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.config.container import Container

COBOL = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. TARIFA.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-SALDO      PIC S9(7)V99.
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM CALC-TARIFA.
           IF WS-SALDO < 0
               MOVE 'NEGATIVO' TO WS-MSG
           END-IF.
       CALC-TARIFA.
           COMPUTE WS-TARIFA = WS-BASE * 1.05.
"""


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Container()))


def _create_project(client: TestClient) -> str:
    resp = client.post(
        "/api/v1/projects",
        data={"name": "core-tarifas", "language_hint": "cobol"},
        files=[("files", ("TARIFA.cbl", COBOL, "text/plain"))],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_openapi_is_available(client: TestClient) -> None:
    assert client.get("/openapi.json").status_code == 200


def test_create_project_returns_id_and_files(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/projects",
        data={"name": "p", "language_hint": "cobol"},
        files=[("files", ("TARIFA.cbl", COBOL, "text/plain"))],
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "p"
    assert "TARIFA.cbl" in body["files"]


def test_get_unknown_project_returns_404(client: TestClient) -> None:
    assert client.get("/api/v1/projects/00000000-0000-0000-0000-000000000000").status_code == 404


def test_full_extraction_flow(client: TestClient) -> None:
    project_id = _create_project(client)

    extract = client.post(f"/api/v1/projects/{project_id}/extract")
    assert extract.status_code == 200, extract.text
    assert extract.json()["rules"] >= 1

    rules = client.get(f"/api/v1/projects/{project_id}/rules")
    assert rules.status_code == 200
    payload = rules.json()
    assert payload  # não vazio
    # rastreabilidade obrigatória (RNF2)
    assert all(r["citation"]["unit"] for r in payload)

    model = client.get(f"/api/v1/projects/{project_id}/model")
    assert model.status_code == 200
    assert any(d["name"] == "WS-SALDO" for d in model.json()["data_elements"])

    artifacts = client.get(f"/api/v1/projects/{project_id}/artifacts")
    assert artifacts.status_code == 200
    kinds = {a["kind"] for a in artifacts.json()}
    assert {"functional_doc", "flow_diagram", "dependency_diagram", "html_report"} <= kinds

    artifact_id = artifacts.json()[0]["id"]
    content = client.get(f"/api/v1/artifacts/{artifact_id}")
    assert content.status_code == 200
    assert content.text.strip() != ""


def test_review_approves_rule(client: TestClient) -> None:
    project_id = _create_project(client)
    client.post(f"/api/v1/projects/{project_id}/extract")
    rule_id = client.get(f"/api/v1/projects/{project_id}/rules").json()[0]["id"]

    resp = client.post(f"/api/v1/rules/{rule_id}/review", json={"action": "approve"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"

    # Persistiu: filtrar por status=approved retorna a regra.
    approved = client.get(f"/api/v1/projects/{project_id}/rules", params={"status": "approved"})
    assert any(r["id"] == rule_id for r in approved.json())


def test_review_edit_requires_statement(client: TestClient) -> None:
    project_id = _create_project(client)
    client.post(f"/api/v1/projects/{project_id}/extract")
    rule_id = client.get(f"/api/v1/projects/{project_id}/rules").json()[0]["id"]

    resp = client.post(f"/api/v1/rules/{rule_id}/review", json={"action": "edit"})
    assert resp.status_code == 422
