"""Serviço de acesso sobre um SQLite migrado e um relógio controlado pelo teste."""

from __future__ import annotations

import pathlib
from datetime import datetime, timedelta, timezone

from alembic import command
from alembic.config import Config

from legacyaas.adapters.outbound.persistence.acesso import RepositorioSqlDeAcesso
from legacyaas.adapters.outbound.persistence.database import create_database
from legacyaas.adapters.outbound.security.senha import CifradorScrypt
from legacyaas.application.acesso import ServicoDeAcesso

ROOT = pathlib.Path(__file__).resolve().parents[3]
SEGREDO = "segredo-do-primeiro-acesso"
SENHA_ADMIN = "senha-da-admin-123"


class Relogio:
    def __init__(self) -> None:
        self.agora = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, **delta: float) -> None:
        self.agora += timedelta(**delta)


def banco_migrado(pasta: pathlib.Path, monkeypatch) -> str:
    url = f"sqlite:///{(pasta / 'acesso.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.delenv("AMBIENTE", raising=False)
    command.upgrade(Config(ROOT / "alembic.ini"), "head")
    return url


def servico(url: str, relogio: Relogio, segredo: str | None = SEGREDO) -> ServicoDeAcesso:
    return ServicoDeAcesso(
        RepositorioSqlDeAcesso(create_database(url)),
        CifradorScrypt(),
        segredo_primeiro_acesso=segredo,
        relogio=relogio,
    )
