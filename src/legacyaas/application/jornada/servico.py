"""Casos de uso da jornada e o executor do agente (spec da Fase 1, seções 4.1, 4.2 e 4.8).

Uma pessoa age (aprovar, ajustar, decidir uma regra...) e a ação é gravada na
hora. O que o agente faz em resposta (narrar uma camada, aplicar um ajuste,
responder uma pergunta) roda em segundo plano, numa tarefa asyncio: cada passo
é gravado, avisado a quem acompanha pelo SSE e seguido da pausa do roteiro,
dividida pela velocidade da execução.

Regras de concorrência:

- Toda gravação de uma execução passa por uma trava em memória. O servidor roda
  numa instância só, então isso basta (decisão 8).
- A ação traz o número do último evento que a aba viu. Se depois dele houve
  ação de pessoa ou mudança de estado de camada, ela é recusada; falas do agente
  não contam (decisão 9).
- Enquanto o agente trabalha numa camada, aprovar, ajustar e gerar de novo nela
  são recusados (decisão 11).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any, Awaitable, Callable, Coroutine, Sequence
from uuid import UUID, uuid4

from legacyaas.application.jornada.provedor import Passo, ProvedorDaJornada
from legacyaas.domain.jornada.auditoria import RegistroAuditoria, ResultadoVerificacao, verificar_cadeia
from legacyaas.domain.jornada.diferencas import Diferencas, diferencas
from legacyaas.domain.jornada.eventos import AGENTE, Evento, TipoEvento
from legacyaas.domain.jornada.jornada import (
    NUMERO_DE_CAMADAS,
    DecisaoRegra,
    EstadoCamada,
    EstadoJornada,
    Jornada,
    TransicaoInvalida,
    VersaoCamada,
)
from legacyaas.domain.jornada.portas import ConflitoDeConcorrencia, RepositorioDaJornada

_log = logging.getLogger(__name__)

PAUSA_ENTRE_CAMADAS_MS = {1: 2300, 2: 2300}
"""Depois de aprovar a camada 1 ou 2, o croqui espera mais: a tela redesenha o mapa."""
PAUSA_PADRAO_ENTRE_CAMADAS_MS = 700

MUDAM_ESTADO = frozenset(
    {
        TipoEvento.CAMADA_INICIADA,
        TipoEvento.CAMADA_PRONTA,
        TipoEvento.CAMADA_APROVADA,
        TipoEvento.CAMADA_AJUSTADA,
        TipoEvento.CAMADA_GERADA_DE_NOVO,
        TipoEvento.REGRA_DECIDIDA,
        TipoEvento.REGRAS_APROVADAS_EM_LOTE,
        TipoEvento.SUGESTAO_DECIDIDA,
        TipoEvento.EXECUCAO_CONCLUIDA,
    }
)
"""Eventos que tornam desatualizada a aba que não os viu, mesmo vindos do agente."""


class ExecucaoNaoEncontrada(LookupError):
    pass


class VersaoNaoEncontrada(LookupError):
    pass


class EventoDesatualizado(RuntimeError):
    """Outra aba ou pessoa agiu antes. `ultimo` é o número do último evento gravado."""

    def __init__(self, ultimo: int) -> None:
        super().__init__(f"a tela está desatualizada: o último evento é o {ultimo}")
        self.ultimo = ultimo


class AgenteOcupado(RuntimeError):
    def __init__(self, camada: int) -> None:
        super().__init__(f"o agente está trabalhando na camada {camada}")
        self.camada = camada


Agora = Callable[[], datetime]
Esperar = Callable[[float], Awaitable[None]]
Avisar = Callable[[Sequence[Evento]], None]


class ServicoDaJornada:
    def __init__(
        self,
        repositorio: RepositorioDaJornada,
        provedor: ProvedorDaJornada,
        *,
        agora: Agora,
        esperar: Esperar,
        avisar: Avisar | None = None,
    ) -> None:
        self._repo = repositorio
        self._provedor = provedor
        self._agora = agora
        self._esperar = esperar
        self._avisar = avisar or (lambda eventos: None)
        self._jornadas: dict[UUID, Jornada] = {}
        self._travas: dict[UUID, asyncio.Lock] = {}
        self._ocupadas: dict[UUID, set[int]] = {}
        self._tarefas: set[asyncio.Task[None]] = set()

    # ================================================================ ações de pessoas

    async def iniciar(self, *, autor: str, velocidade: float = 1) -> UUID:
        execucao_id = uuid4()
        jornada = Jornada.iniciar(
            execucao_id,
            fonte=self._provedor.fonte()["nome"],
            modo=self._provedor.modo,
            autor=autor,
            agora=self._agora(),
            velocidade=velocidade,
        )
        async with self._trava(execucao_id):
            await self._anexar(execucao_id, jornada, list(jornada.eventos), esperado=0)
        self._jornadas[execucao_id] = jornada
        self._agendar_camada(execucao_id, 0)
        return execucao_id

    async def aprovar(self, execucao_id: UUID, camada: int, *, autor: str, visto: int) -> None:
        async with self._trava(execucao_id):
            jornada = await self._preparar(execucao_id, visto, camada_do_gate=camada)
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.aprovar_camada(camada, autor=autor, agora=self._agora())
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)
        if camada + 1 < NUMERO_DE_CAMADAS:
            pausa = PAUSA_ENTRE_CAMADAS_MS.get(camada, PAUSA_PADRAO_ENTRE_CAMADAS_MS)
            self._agendar_camada(execucao_id, camada + 1, pausa_ms=pausa)
        else:
            self._agendar(self._narrar_resultado(execucao_id, lambda estado: self._provedor.concluir(estado)))

    async def ajustar(self, execucao_id: UUID, camada: int, pedido: str, *, autor: str, visto: int) -> None:
        pedido = pedido.strip()
        if not pedido:
            raise ValueError("o pedido de ajuste está vazio")
        await self._registrar_pessoa(
            execucao_id, TipoEvento.PERGUNTA, {"texto": pedido, "ajuste": camada}, autor=autor, visto=visto, gate=camada
        )
        self._agendar(self._refazer(execucao_id, camada, autor, pedido=pedido), ocupar=(execucao_id, camada))

    async def gerar_de_novo(self, execucao_id: UUID, camada: int, *, autor: str, visto: int) -> None:
        async with self._trava(execucao_id):
            jornada = await self._preparar(execucao_id, visto, camada_do_gate=camada)
            _exigir_revisao(jornada, camada, "gerar de novo")
        self._agendar(self._refazer(execucao_id, camada, autor, pedido=None), ocupar=(execucao_id, camada))

    async def decidir_regra(
        self,
        execucao_id: UUID,
        regra: str,
        decisao: DecisaoRegra,
        *,
        autor: str,
        visto: int,
        texto: str | None = None,
    ) -> None:
        async with self._trava(execucao_id):
            jornada = await self._preparar(execucao_id, visto)
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.decidir_regra(regra, decisao, autor=autor, agora=self._agora(), texto=texto)
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)
        if decisao is DecisaoRegra.CORRIGIR:
            self._agendar(self._narrar_resultado(execucao_id, lambda e: self._provedor.reagir_a_correcao(e, regra)))

    async def aprovar_regras_em_lote(self, execucao_id: UUID, *, autor: str, visto: int) -> None:
        async with self._trava(execucao_id):
            jornada = await self._preparar(execucao_id, visto)
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.aprovar_regras_em_lote(autor=autor, agora=self._agora())
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)

    async def decidir_sugestao(self, execucao_id: UUID, sugestao: str, *, guardar: bool, autor: str, visto: int) -> None:
        async with self._trava(execucao_id):
            jornada = await self._preparar(execucao_id, visto)
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.decidir_sugestao(sugestao, guardar=guardar, autor=autor, agora=self._agora())
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)

    async def perguntar(self, execucao_id: UUID, texto: str, *, autor: str, visto: int) -> None:
        pergunta = _texto(texto)
        await self._registrar_pessoa(execucao_id, TipoEvento.PERGUNTA, {"texto": pergunta}, autor=autor, visto=visto)
        self._agendar(self._narrar_resultado(execucao_id, lambda e: self._provedor.responder(e, pergunta)))

    async def perguntar_especialista(self, execucao_id: UUID, texto: str, *, autor: str, visto: int) -> None:
        conteudo = {"texto": _texto(texto)}
        await self._registrar_pessoa(execucao_id, TipoEvento.PERGUNTA_ESPECIALISTA, conteudo, autor=autor, visto=visto)

    async def gerar_convivencia(self, execucao_id: UUID, *, autor: str, visto: int) -> None:
        async with self._trava(execucao_id):
            await self._preparar(execucao_id, visto)
        self._agendar(self._narrar_resultado(execucao_id, lambda e: self._provedor.gerar_convivencia(e)))

    # ================================================================ retomada e espera

    async def retomar(self) -> list[UUID]:
        """Ao ligar: recomeça camadas interrompidas e começa as liberadas que ficaram paradas."""
        retomadas = []
        for execucao_id in await asyncio.to_thread(self._repo.em_andamento):
            estado = (await self._carregar(execucao_id)).estado
            pendentes = estado.camadas_interrompidas() or [
                n for n, e in estado.camadas.items() if e is EstadoCamada.LIBERADA
            ]
            for camada in pendentes:
                self._agendar_camada(execucao_id, camada)
            if pendentes:
                retomadas.append(execucao_id)
        return retomadas

    async def ocioso(self) -> None:
        """Espera o agente terminar tudo o que foi pedido (usado em testes e ao desligar)."""
        while self._tarefas:
            await asyncio.gather(*list(self._tarefas), return_exceptions=True)

    # ================================================================ leitura

    def estado(self, execucao_id: UUID) -> EstadoJornada:
        return self._carregar_agora(execucao_id).estado

    def mais_recente(self) -> UUID | None:
        return self._repo.mais_recente()

    def eventos(self, execucao_id: UUID, desde: int = 0) -> list[Evento]:
        eventos = self._repo.eventos(execucao_id, desde)
        if not eventos and desde == 0:
            raise ExecucaoNaoEncontrada(str(execucao_id))
        return eventos

    def existe(self, execucao_id: UUID) -> bool:
        try:
            self._carregar_agora(execucao_id)
        except ExecucaoNaoEncontrada:
            return False
        return True

    def versao(self, execucao_id: UUID, camada: int, numero: int) -> VersaoCamada:
        self._carregar_agora(execucao_id)
        versao = self._repo.versao(execucao_id, camada, numero)
        if versao is None:
            raise VersaoNaoEncontrada(f"camada {camada}, versão {numero}")
        return versao

    def diferencas(self, execucao_id: UUID, camada: int, *, de: int, para: int) -> Diferencas:
        return diferencas(
            self.versao(execucao_id, camada, de).conteudo, self.versao(execucao_id, camada, para).conteudo
        )

    def auditoria(self, execucao_id: UUID) -> list[RegistroAuditoria]:
        self._carregar_agora(execucao_id)
        return self._repo.auditoria(execucao_id)

    def verificar_auditoria(self, execucao_id: UUID) -> ResultadoVerificacao:
        return verificar_cadeia(self.auditoria(execucao_id))

    def fonte(self) -> dict[str, Any]:
        return dict(self._provedor.fonte())

    # ================================================================ trabalho do agente

    def _agendar_camada(self, execucao_id: UUID, camada: int, *, pausa_ms: float = 0) -> None:
        self._agendar(self._rodar_camada(execucao_id, camada, pausa_ms), ocupar=(execucao_id, camada))

    async def _rodar_camada(self, execucao_id: UUID, camada: int, pausa_ms: float) -> None:
        if pausa_ms:
            await self._pausar(execucao_id, pausa_ms)
        async with self._trava(execucao_id):
            jornada = await self._carregar(execucao_id)
            if jornada.estado.camadas[camada] not in (EstadoCamada.LIBERADA, EstadoCamada.RODANDO):
                return
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.iniciar_camada(camada, agora=self._agora())
            if camada == NUMERO_DE_CAMADAS - 1:
                eventos += self._guardar_sugestoes_abertas(jornada)
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)
            resultado = self._provedor.rodar_camada(jornada.estado, camada)

        await self._narrar(execucao_id, resultado.passos, camada=camada)

        async with self._trava(execucao_id):
            jornada = await self._carregar(execucao_id)
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.concluir_camada(camada, resultado.conteudo, agora=self._agora())
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)

    def _guardar_sugestoes_abertas(self, jornada: Jornada) -> list[Evento]:
        """Pendência da camada 5 (spec, seção 10): o agente consolida o backlog com o que ficou aberto."""
        eventos: list[Evento] = []
        for sugestao, decisao in list(jornada.estado.sugestoes.items()):
            if decisao is None:
                eventos += jornada.decidir_sugestao(sugestao, guardar=True, autor=AGENTE, agora=self._agora())
        return eventos

    async def _refazer(self, execucao_id: UUID, camada: int, autor: str, *, pedido: str | None) -> None:
        """Ajuste (com pedido) ou gerar de novo (sem): narra e, se houver conteúdo, grava a versão."""
        async with self._trava(execucao_id):
            estado = (await self._carregar(execucao_id)).estado
            if pedido is None:
                resultado = self._provedor.gerar_de_novo(estado, camada)
            else:
                resultado = self._provedor.ajustar(estado, camada, pedido)

        await self._narrar(execucao_id, resultado.passos, camada=camada)
        if resultado.conteudo is None:
            return

        async with self._trava(execucao_id):
            jornada = await self._carregar(execucao_id)
            esperado = jornada.estado.ultimo_seq
            agora = self._agora()
            if pedido is None:
                eventos = jornada.gerar_de_novo(camada, conteudo=resultado.conteudo, autor=autor, agora=agora)
            else:
                eventos = jornada.ajustar_camada(
                    camada, pedido=pedido, conteudo=resultado.conteudo, autor=autor, agora=agora
                )
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)

    async def _narrar_resultado(self, execucao_id: UUID, pedir: Callable[[EstadoJornada], Any]) -> None:
        async with self._trava(execucao_id):
            resultado = pedir((await self._carregar(execucao_id)).estado)
        await self._narrar(execucao_id, resultado.passos)

    async def _narrar(self, execucao_id: UUID, passos: Sequence[Passo], *, camada: int | None = None) -> None:
        for passo in passos:
            conteudo = dict(passo.conteudo)
            if passo.pausa_ms:
                conteudo["pausa_ms"] = passo.pausa_ms
            async with self._trava(execucao_id):
                jornada = await self._carregar(execucao_id)
                esperado = jornada.estado.ultimo_seq
                eventos = jornada.registrar(passo.tipo, conteudo, agora=self._agora(), camada=camada)
                await self._anexar(execucao_id, jornada, eventos, esperado=esperado)
            if passo.pausa_ms:
                await self._pausar(execucao_id, passo.pausa_ms)

    async def _pausar(self, execucao_id: UUID, ms: float) -> None:
        velocidade = (await self._carregar(execucao_id)).estado.velocidade
        await self._esperar(ms / velocidade)

    def _agendar(self, trabalho: Coroutine[Any, Any, None], *, ocupar: tuple[UUID, int] | None = None) -> None:
        if ocupar:
            self._ocupadas.setdefault(ocupar[0], set()).add(ocupar[1])

        async def executar() -> None:
            try:
                await trabalho
            except asyncio.CancelledError:
                raise
            except Exception:
                # O agente não derruba o servidor. Na pior hipótese, a camada fica "Rodando"
                # e recomeça quando o servidor religar.
                _log.exception("o agente falhou numa tarefa da jornada")
            finally:
                if ocupar:
                    self._ocupadas.get(ocupar[0], set()).discard(ocupar[1])

        tarefa = asyncio.get_running_loop().create_task(executar())
        self._tarefas.add(tarefa)
        tarefa.add_done_callback(self._tarefas.discard)

    # ================================================================ apoio

    def _trava(self, execucao_id: UUID) -> asyncio.Lock:
        return self._travas.setdefault(execucao_id, asyncio.Lock())

    async def _carregar(self, execucao_id: UUID) -> Jornada:
        jornada = self._jornadas.get(execucao_id)
        if jornada is None:
            jornada = await asyncio.to_thread(self._repo.carregar, execucao_id)
            if jornada is None:
                raise ExecucaoNaoEncontrada(str(execucao_id))
            self._jornadas[execucao_id] = jornada
        return jornada

    def _carregar_agora(self, execucao_id: UUID) -> Jornada:
        jornada = self._jornadas.get(execucao_id) or self._repo.carregar(execucao_id)
        if jornada is None:
            raise ExecucaoNaoEncontrada(str(execucao_id))
        return jornada

    async def _preparar(self, execucao_id: UUID, visto: int, *, camada_do_gate: int | None = None) -> Jornada:
        """Carrega a jornada e confere se a ação ainda vale: agente livre e aba em dia."""
        jornada = await self._carregar(execucao_id)
        if camada_do_gate is not None and camada_do_gate in self._ocupadas.get(execucao_id, set()):
            raise AgenteOcupado(camada_do_gate)
        ultimo = jornada.estado.ultimo_seq
        if visto > ultimo or visto < 0:
            raise EventoDesatualizado(ultimo)
        if any(e.autor != AGENTE or e.tipo in MUDAM_ESTADO for e in jornada.eventos[visto:]):
            raise EventoDesatualizado(ultimo)
        return jornada

    async def _registrar_pessoa(
        self,
        execucao_id: UUID,
        tipo: TipoEvento,
        conteudo: dict[str, Any],
        *,
        autor: str,
        visto: int,
        gate: int | None = None,
    ) -> None:
        async with self._trava(execucao_id):
            jornada = await self._preparar(execucao_id, visto, camada_do_gate=gate)
            if gate is not None:
                _exigir_revisao(jornada, gate, "ajustar")
            esperado = jornada.estado.ultimo_seq
            eventos = jornada.registrar(tipo, conteudo, autor=autor, agora=self._agora())
            await self._anexar(execucao_id, jornada, eventos, esperado=esperado)

    async def _anexar(self, execucao_id: UUID, jornada: Jornada, eventos: list[Evento], *, esperado: int) -> None:
        """Grava e avisa. Se a gravação falhar, a jornada em memória é descartada e relida depois."""
        try:
            await asyncio.to_thread(self._repo.anexar, eventos, esperado=esperado)
        except ConflitoDeConcorrencia:
            self._jornadas.pop(execucao_id, None)
            raise EventoDesatualizado(esperado) from None
        except Exception:
            self._jornadas.pop(execucao_id, None)
            raise
        self._jornadas[execucao_id] = jornada
        self._avisar(eventos)


def _exigir_revisao(jornada: Jornada, camada: int, acao: str) -> None:
    estado = jornada.estado.camadas.get(camada)
    if estado is not EstadoCamada.EM_REVISAO:
        situacao = estado.value if estado else "inexistente"
        raise TransicaoInvalida(f"não dá para {acao} a camada {camada}: ela está {situacao}")


def _texto(valor: str) -> str:
    texto = valor.strip()
    if not texto:
        raise ValueError("o texto está vazio")
    return texto
