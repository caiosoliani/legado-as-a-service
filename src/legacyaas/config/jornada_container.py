"""Monta a jornada: repositório SQL, provedor de demonstração, relógio e canal do SSE.

Nesta fase o único provedor é o de demonstração. Na Fase 2, um provedor ligado ao
motor entra aqui, sem que rotas, casos de uso ou tela mudem.
"""

from __future__ import annotations

import asyncio
import functools
from datetime import datetime, timezone
from typing import Callable
from uuid import UUID

from sqlalchemy import Engine

from legacyaas.adapters.inbound.api.jornada_router import CanalDeEventos
from legacyaas.adapters.outbound.jornada.demo import ProvedorDemonstracao
from legacyaas.adapters.outbound.persistence.acesso import RepositorioSqlDeAcesso
from legacyaas.adapters.outbound.persistence.jornada import RepositorioSqlDaJornada
from legacyaas.application.jornada import ServicoDaJornada
from legacyaas.application.jornada.servico import Agora, Esperar


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


async def esperar_de_verdade(ms: float) -> None:
    await asyncio.sleep(ms / 1000)


def montar_jornada(
    database: Engine, *, agora: Agora | None = None, esperar: Esperar | None = None
) -> tuple[ServicoDaJornada, CanalDeEventos]:
    canal = CanalDeEventos()
    servico = ServicoDaJornada(
        RepositorioSqlDaJornada(database),
        ProvedorDemonstracao(),
        agora=agora or agora_utc,
        esperar=esperar or esperar_de_verdade,
        avisar=canal.publicar,
    )
    return servico, canal


def nomes_dos_usuarios(database: Engine) -> Callable[[str], tuple[str, str] | None]:
    """Nome e cargo de quem fez cada coisa (decisão 10). O agente e o modo local não têm."""
    repositorio = RepositorioSqlDeAcesso(database)

    @functools.lru_cache(maxsize=256)
    def nome(autor: str) -> tuple[str, str] | None:
        try:
            usuario = repositorio.usuario(UUID(autor))
        except ValueError:
            return None
        return (usuario.nome, usuario.cargo) if usuario else None

    return nome
