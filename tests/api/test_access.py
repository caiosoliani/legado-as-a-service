"""T3 a T5 da Fase 0: senha única e /health."""

from __future__ import annotations

import base64

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.config.settings import Settings

USER, PASSWORD = "grupo", "senha:ção"  # dois-pontos e acentos são válidos na senha


@pytest.fixture
def client() -> TestClient:
    # Banco inalcançável de propósito: /health não pode depender dele (T5).
    settings = Settings(
        database_url="postgresql://x:x@127.0.0.1:1/x", credentials=(USER, PASSWORD), version="abc123"
    )
    return TestClient(create_app(settings=settings))


def _basic(user: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


@pytest.mark.parametrize(
    "headers",
    [
        {},
        _basic(USER, "errada"),
        _basic("outro", PASSWORD),
        {"Authorization": "Basic %%%"},
        {"Authorization": "Basic"},
        {"Authorization": "Bearer abc"},
    ],
    ids=["ausente", "senha-errada", "usuario-errado", "base64-invalido", "vazio", "outro-esquema"],
)
@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/"),
        ("GET", "/docs"),
        ("GET", "/openapi.json"),
        ("POST", "/api/v1/projects"),
        ("POST", "/health"),
        ("GET", "/health/banco"),
        ("GET", "/nao-existe"),
    ],
)
def test_everything_else_requires_password(
    client: TestClient, method: str, path: str, headers: dict[str, str]
) -> None:
    resp = client.request(method, path, headers=headers)
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"].startswith("Basic ")


def test_right_password_opens_dashboard_and_docs(client: TestClient) -> None:
    headers = _basic(USER, PASSWORD)
    assert "<html" in client.get("/", headers=headers).text
    assert client.get("/docs", headers=headers).status_code == 200


def test_health_is_public_and_shows_version(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["versao"] == "abc123"


def test_without_credentials_configured_app_is_open() -> None:
    assert TestClient(create_app()).get("/").status_code == 200
