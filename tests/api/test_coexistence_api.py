"""Testes da API REST do Módulo B (Convivência)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app

OP = "calcular-tarifa"


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_seed_operation_is_present(client: TestClient) -> None:
    resp = client.get("/api/v1/operations")
    assert resp.status_code == 200
    ids = {o["id"] for o in resp.json()}
    assert OP in ids
    op = next(o for o in resp.json() if o["id"] == OP)
    assert op["rule_refs"]  # rastreabilidade B→A


def test_register_operation_defaults_to_legacy_only(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/operations",
        json={"id": "consulta-saldo", "description": "Consulta de saldo", "rule_refs": ["X.cbl:1"]},
    )
    assert resp.status_code == 201
    assert resp.json()["strategy"]["kind"] == "legacy_only"


def test_set_strategy_and_invoke_shadow(client: TestClient) -> None:
    client.put(f"/api/v1/operations/{OP}/strategy", json={"kind": "shadow"})
    resp = client.post(f"/api/v1/operations/{OP}/invoke", json={"base": 100})
    assert resp.status_code == 200
    body = resp.json()
    assert body["served_by"] == "legacy"
    assert body["response"]["tarifa"] == 105.0
    assert body["divergence"] is None  # moderno bate com o legado


def test_parity_report_after_shadow_traffic(client: TestClient) -> None:
    client.put(f"/api/v1/operations/{OP}/strategy", json={"kind": "shadow"})
    for base in range(12):
        client.post(f"/api/v1/operations/{OP}/invoke", json={"base": base})
    resp = client.get(f"/api/v1/operations/{OP}/parity")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 12
    assert body["recommendation"] == "cutover_safe"


def test_invoke_unknown_operation_returns_404(client: TestClient) -> None:
    resp = client.post("/api/v1/operations/inexistente/invoke", json={})
    assert resp.status_code == 404
