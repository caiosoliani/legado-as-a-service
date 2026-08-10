"""Router do Módulo C (dashboard). Serve o HTML unificado no mesmo app de A e B."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from legacyaas.adapters.inbound.dashboard.dashboard_page import render_dashboard
from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.config.container import Container


def create_dashboard_router(container: Container, coexistence: CoexistenceContainer) -> APIRouter:
    router = APIRouter(tags=["dashboard"])

    @router.get("/", response_class=HTMLResponse)
    def home() -> str:
        return render_dashboard(container, coexistence)

    @router.get("/dashboard", response_class=HTMLResponse)
    def dashboard() -> str:
        return render_dashboard(container, coexistence)

    return router
