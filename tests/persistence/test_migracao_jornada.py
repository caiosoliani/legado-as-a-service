"""T12 da spec da Fase 1: a migração 0002 sobe do zero, por cima da 0001, e pode ser repetida."""

from __future__ import annotations

import pytest
from alembic import command
from sqlalchemy import inspect

from legacyaas.adapters.outbound.persistence.database import create_database
from tests.persistence.conftest import alembic

TABELAS = {"usuarios", "convites", "sessoes", "execucoes", "eventos", "versoes_camada", "auditoria"}


def _tabelas(database_url: str) -> set[str]:
    engine = create_database(database_url)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_do_zero_ate_a_ultima(database_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    command.upgrade(alembic(database_url, monkeypatch), "head")
    assert TABELAS <= _tabelas(database_url)


def test_por_cima_da_0001_e_repetida(database_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    config = alembic(database_url, monkeypatch)
    command.upgrade(config, "0001")
    assert not TABELAS & _tabelas(database_url)
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    assert TABELAS <= _tabelas(database_url)


def test_segredos_guardados_so_como_hash(database_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    command.upgrade(alembic(database_url, monkeypatch), "head")
    engine = create_database(database_url)
    try:
        colunas = {t: {c["name"] for c in inspect(engine).get_columns(t)} for t in ("usuarios", "convites", "sessoes")}
    finally:
        engine.dispose()
    assert "senha_hash" in colunas["usuarios"] and "senha" not in colunas["usuarios"]
    assert "token_hash" in colunas["convites"] and "token" not in colunas["convites"]
    assert "token_hash" in colunas["sessoes"] and "token" not in colunas["sessoes"]
