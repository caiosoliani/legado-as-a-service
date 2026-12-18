"""Testes do Módulo C (dashboard) — render, conteúdo, ações e segurança."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.adapters.inbound.dashboard.dashboard_page import render_dashboard
from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.config.container import Container
from legacyaas.domain.model.project import SourceFile, SourceProject


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(seed_demo=True))


def test_dashboard_renders_html(client: TestClient) -> None:
    resp = client.get("/dashboard")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "<!doctype html>" in resp.text.lower()


def test_dashboard_alias_route(client: TestClient) -> None:
    assert client.get("/dashboard").status_code == 200


def test_dashboard_shows_rules_and_coexistence(client: TestClient) -> None:
    html = client.get("/dashboard").text
    assert "WS-TARIFA" in html          # regra extraída (Módulo A)
    assert "TARIFA.cbl" in html         # citação de origem
    assert "calcular-tarifa" in html    # operação (Módulo B)


def test_dashboard_has_action_hooks_and_diagrams(client: TestClient) -> None:
    html = client.get("/dashboard").text
    assert "/api/v1/rules/" in html          # aprovar/rejeitar
    assert "/api/v1/operations/" in html     # estratégia/invoke
    assert "mermaid" in html                 # diagramas embutidos


def test_health_endpoint_still_available(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["service"]


def test_dashboard_escapes_dynamic_content() -> None:
    a, b = Container(), CoexistenceContainer()
    project = SourceProject(
        name="proj",
        files=[SourceFile("X.cbl", "IF <script>alert(1)</script> THEN")],
    )
    a.projects.save(project)
    result = a.extract_rules.execute(project.id)
    a.record_extraction(project.id, result)

    html = render_dashboard(a, b)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_dashboard_renders_when_empty() -> None:
    # Sem projetos, ainda deve renderizar (KPIs zerados + painel do B semeado).
    html = render_dashboard(Container(), CoexistenceContainer())
    assert "<!doctype html>" in html.lower()
    assert "calcular-tarifa" in html
