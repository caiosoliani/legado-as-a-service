"""Jornada e login (spec da Fase 1, seção 7).

Só cria tabelas. `eventos` e `auditoria` recusam UPDATE e DELETE no próprio
banco: a trilha não depende só de o código se comportar bem.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_JSON = sa.JSON().with_variant(JSONB(), "postgresql")
_DATA = sa.DateTime(timezone=True)
_SO_INCLUSAO = ("eventos", "auditoria")


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("cargo", sa.String(120), nullable=False),
        sa.Column("papel", sa.String(20), nullable=False),
        sa.Column("senha_hash", sa.String(255), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("tentativas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("bloqueado_ate", _DATA, nullable=True),
        sa.Column("criado_em", _DATA, nullable=False),
    )
    op.create_table(
        "convites",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("cargo", sa.String(120), nullable=False),
        sa.Column("papel", sa.String(20), nullable=False),
        sa.Column("criado_por", sa.Uuid(), sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("expira_em", _DATA, nullable=False),
        sa.Column("usado_em", _DATA, nullable=True),
        sa.Column("criado_em", _DATA, nullable=False),
    )
    op.create_table(
        "sessoes",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("usuario_id", sa.Uuid(), sa.ForeignKey("usuarios.id"), nullable=False, index=True),
        sa.Column("expira_em", _DATA, nullable=False),
        sa.Column("criada_em", _DATA, nullable=False),
    )
    op.create_table(
        "execucoes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("fonte", sa.String(200), nullable=False),
        sa.Column("modo", sa.String(20), nullable=False),
        sa.Column("velocidade", sa.Float(), nullable=False, server_default="1"),
        sa.Column("autor", sa.String(64), nullable=False),
        sa.Column("criada_em", _DATA, nullable=False, index=True),
        sa.Column("concluida_em", _DATA, nullable=True),
    )
    op.create_table(
        "eventos",
        sa.Column("execucao_id", sa.Uuid(), sa.ForeignKey("execucoes.id"), primary_key=True),
        sa.Column("seq", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("tipo", sa.String(40), nullable=False),
        sa.Column("camada", sa.Integer(), nullable=True),
        sa.Column("tentativa", sa.Integer(), nullable=False),
        sa.Column("autor", sa.String(64), nullable=False),
        sa.Column("conteudo", _JSON, nullable=False),
        sa.Column("quando", _DATA, nullable=False),
    )
    op.create_table(
        "versoes_camada",
        sa.Column("execucao_id", sa.Uuid(), sa.ForeignKey("execucoes.id"), primary_key=True),
        sa.Column("camada", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("numero", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("conteudo", _JSON, nullable=False),
        sa.Column("hash", sa.String(64), nullable=False),
        sa.Column("criada_em", _DATA, nullable=False),
    )
    op.create_table(
        "auditoria",
        sa.Column("execucao_id", sa.Uuid(), sa.ForeignKey("execucoes.id"), primary_key=True),
        sa.Column("seq", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("autor", sa.String(64), nullable=False),
        sa.Column("acao", sa.String(40), nullable=False),
        sa.Column("alvo", sa.String(200), nullable=False),
        sa.Column("hash_conteudo", sa.String(64), nullable=False),
        sa.Column("quando", _DATA, nullable=False),
        sa.Column("hash_anterior", sa.String(64), nullable=False),
        sa.Column("hash", sa.String(64), nullable=False),
    )
    _proteger_contra_alteracao()


def _proteger_contra_alteracao() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE OR REPLACE FUNCTION so_inclusao() RETURNS trigger AS $$ "
            "BEGIN RAISE EXCEPTION 'a tabela % só aceita inclusão', TG_TABLE_NAME; END; "
            "$$ LANGUAGE plpgsql"
        )
        for tabela in _SO_INCLUSAO:
            op.execute(
                f"CREATE TRIGGER {tabela}_so_inclusao BEFORE UPDATE OR DELETE ON {tabela} "
                "FOR EACH ROW EXECUTE FUNCTION so_inclusao()"
            )
            op.execute(
                f"CREATE TRIGGER {tabela}_sem_truncate BEFORE TRUNCATE ON {tabela} "
                "FOR EACH STATEMENT EXECUTE FUNCTION so_inclusao()"
            )
    else:
        for tabela in _SO_INCLUSAO:
            for operacao in ("UPDATE", "DELETE"):
                op.execute(
                    f"CREATE TRIGGER {tabela}_sem_{operacao.lower()} BEFORE {operacao} ON {tabela} "
                    f"BEGIN SELECT RAISE(ABORT, 'a tabela {tabela} só aceita inclusão'); END"
                )


def downgrade() -> None:
    for tabela in ("auditoria", "versoes_camada", "eventos", "execucoes", "sessoes", "convites", "usuarios"):
        op.drop_table(tabela)
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION IF EXISTS so_inclusao()")
