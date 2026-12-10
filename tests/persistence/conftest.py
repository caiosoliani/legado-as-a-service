"""Bancos para os testes de persistência: SQLite sempre; Postgres quando o CI fornece."""

from __future__ import annotations

import os
import pathlib

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, MetaData

from legacyaas.adapters.outbound.persistence.database import create_database

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(params=["sqlite", "postgres"])
def database_url(request: pytest.FixtureRequest, tmp_path: pathlib.Path) -> str:
    if request.param == "sqlite":
        return f"sqlite:///{(tmp_path / 'teste.db').as_posix()}"
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL não definida (o CI define)")
    # Banco descartável e compartilhado entre os testes: cada um parte do zero.
    limpar(create_database(url))
    return url


def limpar(engine: Engine) -> None:
    """Apaga todas as tabelas, inclusive o histórico de migrações."""
    metadata = MetaData()
    metadata.reflect(engine)
    metadata.drop_all(engine)
    engine.dispose()


def alembic(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Config:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.delenv("AMBIENTE", raising=False)
    return Config(ROOT / "alembic.ini")


@pytest.fixture
def banco(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Engine:
    """Banco vazio com todas as migrações aplicadas."""
    command.upgrade(alembic(database_url, monkeypatch), "head")
    engine = create_database(database_url)
    yield engine
    engine.dispose()
