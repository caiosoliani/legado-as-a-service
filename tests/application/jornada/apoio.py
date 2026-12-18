"""Peças para testar os casos de uso da jornada sem banco e sem esperar de verdade."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Sequence
from uuid import UUID

from legacyaas.adapters.outbound.jornada.demo import ProvedorDemonstracao
from legacyaas.application.jornada import ServicoDaJornada
from legacyaas.domain.jornada import Evento, Jornada, VersaoCamada
from legacyaas.domain.jornada.auditoria import RegistroAuditoria, auditar
from legacyaas.domain.jornada.portas import ConflitoDeConcorrencia

ANA = "11111111-1111-1111-1111-111111111111"
BETO = "22222222-2222-2222-2222-222222222222"

PROVEDOR = ProvedorDemonstracao()


class RepositorioEmMemoria:
    """Mesmo contrato do repositório SQL: só acrescenta e recusa quem chega atrasado."""

    def __init__(self) -> None:
        self.gravados: dict[UUID, list[Evento]] = {}

    def anexar(self, eventos: Sequence[Evento], *, esperado: int) -> None:
        if not eventos:
            return
        lista = self.gravados.setdefault(eventos[0].execucao_id, [])
        if len(lista) != esperado:
            raise ConflitoDeConcorrencia(f"esperava {esperado}, há {len(lista)}")
        lista.extend(eventos)

    def carregar(self, execucao_id: UUID) -> Jornada | None:
        eventos = self.gravados.get(execucao_id)
        return Jornada.reconstruir(eventos) if eventos else None

    def eventos(self, execucao_id: UUID, desde: int = 0) -> list[Evento]:
        return [e for e in self.gravados.get(execucao_id, []) if e.seq > desde]

    def versao(self, execucao_id: UUID, camada: int, numero: int) -> VersaoCamada | None:
        jornada = self.carregar(execucao_id)
        versoes = jornada.estado.versoes.get(camada, []) if jornada else []
        return next((v for v in versoes if v.numero == numero), None)

    def auditoria(self, execucao_id: UUID) -> list[RegistroAuditoria]:
        return auditar(self.gravados.get(execucao_id, []))

    def mais_recente(self) -> UUID | None:
        return next(reversed(self.gravados), None)

    def em_andamento(self) -> list[UUID]:
        return [i for i in self.gravados if not self.carregar(i).estado.concluida]


class Relogio:
    """Hora que anda um segundo por consulta e esperas instantâneas, mas registradas."""

    def __init__(self) -> None:
        self.hora = datetime(2026, 12, 12, 14, 0, tzinfo=timezone.utc)
        self.esperas: list[float] = []
        self.segurar = False
        self._solta: asyncio.Event | None = None

    def agora(self) -> datetime:
        self.hora += timedelta(seconds=1)
        return self.hora

    async def esperar(self, ms: float) -> None:
        """Com `segurar`, o agente para na próxima pausa até o teste chamar `soltar`."""
        self.esperas.append(ms)
        if self.segurar:
            self._solta = self._solta or asyncio.Event()
            await self._solta.wait()
        await asyncio.sleep(0)

    def soltar(self) -> None:
        self.segurar = False
        if self._solta:
            self._solta.set()


class Avisos:
    def __init__(self) -> None:
        self.recebidos: list[Evento] = []

    def __call__(self, eventos: Sequence[Evento]) -> None:
        self.recebidos.extend(eventos)


def montar(repo: RepositorioEmMemoria | None = None) -> tuple[ServicoDaJornada, RepositorioEmMemoria, Relogio, Avisos]:
    repo = repo or RepositorioEmMemoria()
    relogio, avisos = Relogio(), Avisos()
    servico = ServicoDaJornada(repo, PROVEDOR, agora=relogio.agora, esperar=relogio.esperar, avisar=avisos)
    return servico, repo, relogio, avisos


def interrompida_na_camada_2(repo) -> UUID:
    """Grava uma jornada com as camadas 0 e 1 aprovadas e a 2 parada no meio da narração."""
    agora = datetime(2026, 12, 12, 9, 0, tzinfo=timezone.utc)
    jornada = Jornada.iniciar(UUID(int=7), fonte="SIGECC", modo="demonstracao", autor=ANA, agora=agora)
    for n in (0, 1):
        jornada.iniciar_camada(n, agora=agora)
        resultado = PROVEDOR.rodar_camada(jornada.estado, n)
        for passo in resultado.passos:
            jornada.registrar(passo.tipo, passo.conteudo, agora=agora)
        jornada.concluir_camada(n, resultado.conteudo, agora=agora)
        jornada.aprovar_camada(n, autor=ANA, agora=agora)
    jornada.iniciar_camada(2, agora=agora)
    for passo in PROVEDOR.rodar_camada(jornada.estado, 2).passos[:7]:  # até a sugestão S3
        jornada.registrar(passo.tipo, passo.conteudo, agora=agora)
    repo.anexar(jornada.eventos, esperado=0)
    return jornada.estado.execucao_id
