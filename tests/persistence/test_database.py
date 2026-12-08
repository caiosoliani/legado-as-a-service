"""T6 e T7 da Fase 0: conexão com o banco, /health/banco e migrações."""

from __future__ import annotations

import os
import pathlib

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import text

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.adapters.outbound.persistence.database import create_database
from legacyaas.config.settings import Settings

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(params=["sqlite", "postgres"])
def database_url(request: pytest.FixtureRequest, tmp_path: pathlib.Path) -> str:
    if request.param == "sqlite":
        return f"sqlite:///{(tmp_path / 'teste.db').as_posix()}"
    # Banco descartável: o teste apaga o histórico de migrações dele.
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL não definida (o CI define)")
    return url


def test_health_banco_ok(database_url: str) -> None:
    resp = TestClient(create_app(settings=Settings(database_url=database_url))).get("/health/banco")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_health_banco_unavailable_does_not_leak(caplog: pytest.LogCaptureFixture) -> None:
    settings = Settings(database_url="postgresql://usuario:segredo@127.0.0.1:1/base")
    resp = TestClient(create_app(settings=settings)).get("/health/banco")
    assert resp.status_code == 503
    assert resp.json() == {"status": "indisponivel"}
    assert "segredo" not in caplog.text
    assert "127.0.0.1" not in caplog.text


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_provider_urls_use_psycopg(scheme: str) -> None:
    # O Neon entrega a URL sem o nome do driver.
    engine = create_database(f"{scheme}://u:p@host/base?sslmode=require")
    assert engine.url.drivername == "postgresql+psycopg"
    assert engine.url.query["sslmode"] == "require"


@pytest.mark.parametrize("url", ["segredo", "banco-desconhecido://u:segredo@host/base"])
def test_invalid_url_error_does_not_leak(url: str) -> None:
    with pytest.raises(ValueError, match="DATABASE_URL") as error:
        create_database(url)
    assert "segredo" not in str(error.value)


def test_migrations_run_from_scratch_and_can_repeat(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = create_database(database_url)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))

    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(ROOT / "alembic.ini")
    command.upgrade(config, "head")
    command.upgrade(config, "head")

    with engine.connect() as connection:
        versions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    engine.dispose()
    assert versions == [ScriptDirectory.from_config(config).get_current_head()]
