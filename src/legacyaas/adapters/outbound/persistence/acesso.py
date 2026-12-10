"""Repositório de usuários, convites e sessões em SQL."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import Engine, Table

from legacyaas.adapters.outbound.persistence import tabelas as t
from legacyaas.domain.acesso import Convite, Papel, Sessao, Usuario


class RepositorioSqlDeAcesso:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    # ------------------------------------------------------------ usuários

    def contar_usuarios(self) -> int:
        with self._engine.connect() as c:
            return c.execute(sa.select(sa.func.count()).select_from(t.usuarios)).scalar_one()

    def usuario(self, usuario_id: UUID) -> Usuario | None:
        return self._um_usuario(t.usuarios.c.id == usuario_id)

    def usuario_por_email(self, email: str) -> Usuario | None:
        return self._um_usuario(t.usuarios.c.email == email)

    def usuarios(self) -> list[Usuario]:
        with self._engine.connect() as c:
            return [_usuario(linha) for linha in c.execute(sa.select(t.usuarios)).mappings()]

    def salvar_usuario(self, usuario: Usuario) -> None:
        self._gravar(t.usuarios, t.usuarios.c.id, usuario.id, {**asdict(usuario), "papel": usuario.papel.value})

    def _um_usuario(self, condicao: Any) -> Usuario | None:
        with self._engine.connect() as c:
            linha = c.execute(sa.select(t.usuarios).where(condicao)).mappings().first()
        return _usuario(linha) if linha else None

    # ------------------------------------------------------------ convites

    def convite(self, token_hash: str) -> Convite | None:
        with self._engine.connect() as c:
            linha = c.execute(sa.select(t.convites).where(t.convites.c.token_hash == token_hash)).mappings().first()
        return Convite(**{**linha, "papel": Papel(linha["papel"])}) if linha else None

    def salvar_convite(self, convite: Convite) -> None:
        dados = {**asdict(convite), "papel": convite.papel.value}
        self._gravar(t.convites, t.convites.c.token_hash, convite.token_hash, dados)

    # ------------------------------------------------------------ sessões

    def sessao(self, token_hash: str) -> Sessao | None:
        with self._engine.connect() as c:
            linha = c.execute(sa.select(t.sessoes).where(t.sessoes.c.token_hash == token_hash)).mappings().first()
        return Sessao(**linha) if linha else None

    def criar_sessao(self, sessao: Sessao) -> None:
        with self._engine.begin() as c:
            c.execute(t.sessoes.insert().values(**asdict(sessao)))

    def apagar_sessao(self, token_hash: str) -> None:
        with self._engine.begin() as c:
            c.execute(t.sessoes.delete().where(t.sessoes.c.token_hash == token_hash))

    def apagar_sessoes_do_usuario(self, usuario_id: UUID) -> None:
        with self._engine.begin() as c:
            c.execute(t.sessoes.delete().where(t.sessoes.c.usuario_id == usuario_id))

    # ------------------------------------------------------------ apoio

    def _gravar(self, tabela: Table, chave: Any, valor: Any, dados: dict[str, Any]) -> None:
        """Atualiza se existe, senão inclui. Volume pequeno: duas consultas bastam."""
        with self._engine.begin() as c:
            if c.execute(sa.select(chave).where(chave == valor)).first():
                c.execute(tabela.update().where(chave == valor).values(**dados))
            else:
                c.execute(tabela.insert().values(**dados))


def _usuario(linha: Any) -> Usuario:
    return Usuario(**{**linha, "papel": Papel(linha["papel"])})
