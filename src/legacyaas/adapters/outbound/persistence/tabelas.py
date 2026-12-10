"""Tabelas da jornada, no mesmo formato da migração 0002.

A migração é a fonte da verdade do esquema; estas definições só servem para o
SQLAlchemy montar as consultas.
"""

from __future__ import annotations

from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Dialect


class DataUTC(sa.TypeDecorator):
    """Grava sempre em UTC e devolve sempre com fuso, inclusive no SQLite.

    O hash da auditoria usa a data em texto ISO: sem isso, a mesma data voltaria
    do SQLite sem fuso e a verificação acusaria adulteração.
    """

    impl = sa.DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("data sem fuso horário")
        utc = value.astimezone(timezone.utc)
        return utc.replace(tzinfo=None) if dialect.name == "sqlite" else utc

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


JSON = sa.JSON().with_variant(JSONB(), "postgresql")

metadata = sa.MetaData()

execucoes = sa.Table(
    "execucoes",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("fonte", sa.String(200), nullable=False),
    sa.Column("modo", sa.String(20), nullable=False),
    sa.Column("velocidade", sa.Float(), nullable=False),
    sa.Column("autor", sa.String(64), nullable=False),
    sa.Column("criada_em", DataUTC(), nullable=False),
    sa.Column("concluida_em", DataUTC(), nullable=True),
)

eventos = sa.Table(
    "eventos",
    metadata,
    sa.Column("execucao_id", sa.Uuid(), primary_key=True),
    sa.Column("seq", sa.Integer(), primary_key=True, autoincrement=False),
    sa.Column("tipo", sa.String(40), nullable=False),
    sa.Column("camada", sa.Integer(), nullable=True),
    sa.Column("tentativa", sa.Integer(), nullable=False),
    sa.Column("autor", sa.String(64), nullable=False),
    sa.Column("conteudo", JSON, nullable=False),
    sa.Column("quando", DataUTC(), nullable=False),
)

versoes_camada = sa.Table(
    "versoes_camada",
    metadata,
    sa.Column("execucao_id", sa.Uuid(), primary_key=True),
    sa.Column("camada", sa.Integer(), primary_key=True, autoincrement=False),
    sa.Column("numero", sa.Integer(), primary_key=True, autoincrement=False),
    sa.Column("conteudo", JSON, nullable=False),
    sa.Column("hash", sa.String(64), nullable=False),
    sa.Column("criada_em", DataUTC(), nullable=False),
)

auditoria = sa.Table(
    "auditoria",
    metadata,
    sa.Column("execucao_id", sa.Uuid(), primary_key=True),
    sa.Column("seq", sa.Integer(), primary_key=True, autoincrement=False),
    sa.Column("autor", sa.String(64), nullable=False),
    sa.Column("acao", sa.String(40), nullable=False),
    sa.Column("alvo", sa.String(200), nullable=False),
    sa.Column("hash_conteudo", sa.String(64), nullable=False),
    sa.Column("quando", DataUTC(), nullable=False),
    sa.Column("hash_anterior", sa.String(64), nullable=False),
    sa.Column("hash", sa.String(64), nullable=False),
)

usuarios = sa.Table(
    "usuarios",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("nome", sa.String(120), nullable=False),
    sa.Column("email", sa.String(254), nullable=False, unique=True),
    sa.Column("cargo", sa.String(120), nullable=False),
    sa.Column("papel", sa.String(20), nullable=False),
    sa.Column("senha_hash", sa.String(255), nullable=False),
    sa.Column("ativo", sa.Boolean(), nullable=False),
    sa.Column("tentativas", sa.Integer(), nullable=False),
    sa.Column("bloqueado_ate", DataUTC(), nullable=True),
    sa.Column("criado_em", DataUTC(), nullable=False),
)

convites = sa.Table(
    "convites",
    metadata,
    sa.Column("token_hash", sa.String(64), primary_key=True),
    sa.Column("email", sa.String(254), nullable=False),
    sa.Column("nome", sa.String(120), nullable=False),
    sa.Column("cargo", sa.String(120), nullable=False),
    sa.Column("papel", sa.String(20), nullable=False),
    sa.Column("criado_por", sa.Uuid(), nullable=True),
    sa.Column("expira_em", DataUTC(), nullable=False),
    sa.Column("usado_em", DataUTC(), nullable=True),
    sa.Column("criado_em", DataUTC(), nullable=False),
)

sessoes = sa.Table(
    "sessoes",
    metadata,
    sa.Column("token_hash", sa.String(64), primary_key=True),
    sa.Column("usuario_id", sa.Uuid(), nullable=False),
    sa.Column("expira_em", DataUTC(), nullable=False),
    sa.Column("criada_em", DataUTC(), nullable=False),
)
