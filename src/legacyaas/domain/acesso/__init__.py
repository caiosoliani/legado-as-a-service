"""Quem pode entrar: usuários, convites e sessões (spec da Fase 1, seção 4.7)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Protocol, runtime_checkable
from uuid import UUID

VALIDADE_DO_CONVITE = timedelta(hours=72)
VALIDADE_DA_SESSAO = timedelta(hours=12)
TENTATIVAS_ANTES_DO_BLOQUEIO = 5
DURACAO_DO_BLOQUEIO = timedelta(minutes=15)
TAMANHO_MINIMO_DA_SENHA = 12


class Papel(str, Enum):
    ADMIN = "admin"
    ANALISTA = "analista"


class AcessoNegado(PermissionError):
    pass


class ConviteInvalido(ValueError):
    pass


class PrimeiroAcessoEncerrado(RuntimeError):
    pass


class SenhaFraca(ValueError):
    pass


class DadosInvalidos(ValueError):
    pass


@dataclass(frozen=True)
class Usuario:
    id: UUID
    nome: str
    email: str
    cargo: str
    papel: Papel
    senha_hash: str
    criado_em: datetime
    ativo: bool = True
    tentativas: int = 0
    bloqueado_ate: datetime | None = None


@dataclass(frozen=True)
class Convite:
    token_hash: str
    email: str
    nome: str
    cargo: str
    papel: Papel
    criado_por: UUID | None
    expira_em: datetime
    criado_em: datetime
    usado_em: datetime | None = None


@dataclass(frozen=True)
class Sessao:
    token_hash: str
    usuario_id: UUID
    expira_em: datetime
    criada_em: datetime


@runtime_checkable
class CifradorDeSenha(Protocol):
    def gerar(self, senha: str) -> str: ...

    def conferir(self, senha: str, guardado: str) -> bool: ...


@runtime_checkable
class RepositorioDeAcesso(Protocol):
    def contar_usuarios(self) -> int: ...

    def usuario(self, usuario_id: UUID) -> Usuario | None: ...

    def usuario_por_email(self, email: str) -> Usuario | None: ...

    def usuarios(self) -> list[Usuario]: ...

    def salvar_usuario(self, usuario: Usuario) -> None: ...

    def convite(self, token_hash: str) -> Convite | None: ...

    def salvar_convite(self, convite: Convite) -> None: ...

    def sessao(self, token_hash: str) -> Sessao | None: ...

    def criar_sessao(self, sessao: Sessao) -> None: ...

    def apagar_sessao(self, token_hash: str) -> None: ...

    def apagar_sessoes_do_usuario(self, usuario_id: UUID) -> None: ...
