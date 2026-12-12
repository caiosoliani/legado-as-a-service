"""A jornada de uma execução: camadas, versões, regras e sugestões.

`Jornada` recebe comandos (aprovar, ajustar, decidir uma regra...), confere se a
transição é válida e, se for, emite eventos. `EstadoJornada` é a soma desses
eventos. Reconstruir a jornada a partir dos eventos gravados dá exatamente o
mesmo estado: é isso que permite fechar o navegador ou reiniciar o servidor sem
perder nada (spec da Fase 1, seções 4.1 e 4.2).

O domínio não lê relógio nem banco: a hora chega como parâmetro `agora` e os
eventos novos são devolvidos para quem chamou gravar.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Iterable, Mapping
from uuid import UUID

from legacyaas.domain.jornada.canonico import hash_de
from legacyaas.domain.jornada.eventos import AGENTE, TIPOS_LIVRES, Evento, TipoEvento

NUMERO_DE_CAMADAS = 6
LIMIAR_CONFIANCA_ALTA = 0.90
"""Abaixo disso, a regra exige decisão individual antes de aprovar a camada."""


class TransicaoInvalida(ValueError):
    """O comando não vale no estado atual. Nenhum evento é emitido."""


class EstadoCamada(str, Enum):
    BLOQUEADA = "bloqueada"
    LIBERADA = "liberada"
    RODANDO = "rodando"
    EM_REVISAO = "em_revisao"
    APROVADA = "aprovada"


class StatusRegra(str, Enum):
    PENDENTE = "pendente"
    APROVADA = "aprovada"
    CORRIGIDA = "corrigida"
    DECISAO_DE_NEGOCIO = "decisao_de_negocio"
    INATIVA = "inativa"


class DecisaoRegra(str, Enum):
    APROVAR = "aprovar"
    CORRIGIR = "corrigir"


@dataclass(frozen=True)
class VersaoCamada:
    camada: int
    numero: int
    conteudo: Mapping[str, Any]
    hash: str


@dataclass
class Regra:
    id: str
    camada: int
    confianca: float
    status: StatusRegra
    conflito_com: str | None = None
    texto_corrigido: str | None = None


@dataclass
class EstadoJornada:
    execucao_id: UUID
    fonte: str = ""
    modo: str = ""
    velocidade: float = 1.0
    camadas: dict[int, EstadoCamada] = field(
        default_factory=lambda: {n: EstadoCamada.BLOQUEADA for n in range(NUMERO_DE_CAMADAS)}
    )
    tentativas: dict[int, int] = field(default_factory=dict)
    versoes: dict[int, list[VersaoCamada]] = field(default_factory=dict)
    versao_aprovada: dict[int, int] = field(default_factory=dict)
    regras: dict[str, Regra] = field(default_factory=dict)
    sugestoes: dict[str, str | None] = field(default_factory=dict)
    origem_das_sugestoes: dict[str, int | None] = field(default_factory=dict)
    incertezas: list[tuple[int | None, str]] = field(default_factory=list)
    perguntas_especialista: list[str] = field(default_factory=list)
    concluida: bool = False
    ultimo_seq: int = 0

    # ------------------------------------------------------------ consultas

    def versao_atual(self, camada: int) -> VersaoCamada | None:
        versoes = self.versoes.get(camada)
        return versoes[-1] if versoes else None

    def camada_ativa(self) -> int | None:
        """A camada em andamento: rodando, em revisão ou liberada para começar."""
        for n in range(NUMERO_DE_CAMADAS):
            if self.camadas[n] in (EstadoCamada.LIBERADA, EstadoCamada.RODANDO, EstadoCamada.EM_REVISAO):
                return n
        return None

    def camadas_interrompidas(self) -> list[int]:
        """Camadas que estavam rodando: depois de reiniciar o servidor, recomeçam."""
        return [n for n, e in self.camadas.items() if e is EstadoCamada.RODANDO]

    def pendencias_do_gate(self, camada: int) -> list[str]:
        """Regras de confiança baixa ainda sem decisão, da menor confiança para a maior."""
        pendentes = [
            r
            for r in self.regras.values()
            if r.camada == camada and r.status is StatusRegra.PENDENTE and r.confianca < LIMIAR_CONFIANCA_ALTA
        ]
        return [r.id for r in sorted(pendentes, key=lambda r: (r.confianca, r.id))]

    def aprovaveis_em_lote(self, camada: int) -> list[str]:
        return [
            r.id
            for r in self.regras.values()
            if r.camada == camada and r.status is StatusRegra.PENDENTE and r.confianca >= LIMIAR_CONFIANCA_ALTA
        ]

    # ------------------------------------------------------------ soma dos eventos

    def aplicar(self, evento: Evento) -> None:
        tipo, c, n = evento.tipo, evento.conteudo, evento.camada
        if tipo is TipoEvento.EXECUCAO_INICIADA:
            self.fonte, self.modo = c["fonte"], c["modo"]
            self.velocidade = float(c.get("velocidade", 1))
            self.camadas[0] = EstadoCamada.LIBERADA
        elif tipo is TipoEvento.CAMADA_INICIADA:
            self.camadas[n] = EstadoCamada.RODANDO
            self.tentativas[n] = evento.tentativa
            self._descartar_produzido_pela_camada(n)
        elif tipo is TipoEvento.CAMADA_PRONTA:
            self._nova_versao(n, c)
            self._registrar_regras(n, c["conteudo"])
            self.camadas[n] = EstadoCamada.EM_REVISAO
        elif tipo is TipoEvento.CAMADA_AJUSTADA:
            self._nova_versao(n, c)
        elif tipo is TipoEvento.CAMADA_GERADA_DE_NOVO:
            if c.get("nova"):
                self._nova_versao(n, c)
        elif tipo is TipoEvento.CAMADA_APROVADA:
            self.camadas[n] = EstadoCamada.APROVADA
            self.versao_aprovada[n] = c["versao"]
            for regra in c.get("regras_aprovadas", []):
                self.regras[regra].status = StatusRegra.APROVADA
            if n + 1 < NUMERO_DE_CAMADAS:
                self.camadas[n + 1] = EstadoCamada.LIBERADA
        elif tipo is TipoEvento.REGRA_DECIDIDA:
            regra = self.regras[c["regra"]]
            if c["decisao"] == DecisaoRegra.CORRIGIR.value:
                regra.status, regra.texto_corrigido = StatusRegra.CORRIGIDA, c["texto"]
            else:
                regra.status = StatusRegra.APROVADA
        elif tipo is TipoEvento.REGRAS_APROVADAS_EM_LOTE:
            for regra in c["regras"]:
                self.regras[regra].status = StatusRegra.APROVADA
        elif tipo is TipoEvento.SUGESTAO:
            self.sugestoes[c["id"]] = None
            self.origem_das_sugestoes[c["id"]] = n
        elif tipo is TipoEvento.SUGESTAO_DECIDIDA:
            self.sugestoes[c["sugestao"]] = c["decisao"]
        elif tipo is TipoEvento.INCERTEZA:
            self.incertezas.append((n, c["texto"]))
        elif tipo is TipoEvento.PERGUNTA_ESPECIALISTA:
            self.perguntas_especialista.append(c["texto"])
        elif tipo is TipoEvento.EXECUCAO_CONCLUIDA:
            self.concluida = True
        self.ultimo_seq = evento.seq

    def _nova_versao(self, camada: int, c: Mapping[str, Any]) -> None:
        versao = VersaoCamada(camada=camada, numero=c["versao"], conteudo=c["conteudo"], hash=c["hash"])
        self.versoes.setdefault(camada, []).append(versao)

    def _registrar_regras(self, camada: int, conteudo: Mapping[str, Any]) -> None:
        for r in conteudo.get("regras", []):
            if r.get("inativa"):
                status = StatusRegra.INATIVA
            elif r.get("conflito_com"):
                status = StatusRegra.DECISAO_DE_NEGOCIO
            else:
                status = StatusRegra.PENDENTE
            self.regras[r["id"]] = Regra(
                id=r["id"], camada=camada, confianca=r["confianca"], status=status, conflito_com=r.get("conflito_com")
            )

    def _descartar_produzido_pela_camada(self, camada: int) -> None:
        """Uma tentativa nova apaga sugestões e incertezas da tentativa interrompida."""
        descartadas = [s for s, origem in self.origem_das_sugestoes.items() if origem == camada]
        for s in descartadas:
            del self.sugestoes[s]
            del self.origem_das_sugestoes[s]
        self.incertezas = [(n, t) for n, t in self.incertezas if n != camada]


class Jornada:
    def __init__(self, estado: EstadoJornada) -> None:
        self._estado = estado
        self._eventos: list[Evento] = []

    # ------------------------------------------------------------ criação

    @classmethod
    def iniciar(
        cls,
        execucao_id: UUID,
        *,
        fonte: str,
        modo: str,
        autor: str,
        agora: datetime,
        velocidade: float | None = None,
    ) -> Jornada:
        """`velocidade` multiplica o ritmo da narração (1 = o do croqui) e vale para a execução inteira."""
        conteudo: dict[str, Any] = {"fonte": fonte, "modo": modo}
        if velocidade is not None:
            if velocidade <= 0:
                raise TransicaoInvalida("a velocidade precisa ser positiva")
            conteudo["velocidade"] = velocidade
        jornada = cls(EstadoJornada(execucao_id=execucao_id))
        jornada._emitir(TipoEvento.EXECUCAO_INICIADA, conteudo, autor, agora, camada=None)
        return jornada

    @classmethod
    def reconstruir(cls, eventos: Iterable[Evento]) -> Jornada:
        eventos = list(eventos)
        if not eventos or eventos[0].tipo is not TipoEvento.EXECUCAO_INICIADA:
            raise ValueError("a jornada começa sempre por execucao_iniciada")
        jornada = cls(EstadoJornada(execucao_id=eventos[0].execucao_id))
        for evento in eventos:
            jornada._estado.aplicar(evento)
            jornada._eventos.append(evento)
        return jornada

    @property
    def estado(self) -> EstadoJornada:
        return self._estado

    @property
    def eventos(self) -> tuple[Evento, ...]:
        return tuple(self._eventos)

    # ------------------------------------------------------------ camadas

    def iniciar_camada(self, camada: int, *, agora: datetime) -> list[Evento]:
        """Começa a camada liberada ou recomeça a que estava rodando, numa tentativa nova."""
        atual = self._camada(camada)
        if atual not in (EstadoCamada.LIBERADA, EstadoCamada.RODANDO):
            raise TransicaoInvalida(f"a camada {camada} está {atual.value} e não pode começar")
        tentativa = self._estado.tentativas.get(camada, 0) + 1
        return self._emitir(TipoEvento.CAMADA_INICIADA, {}, AGENTE, agora, camada=camada, tentativa=tentativa)

    def concluir_camada(self, camada: int, conteudo: Mapping[str, Any], *, agora: datetime) -> list[Evento]:
        self._exigir(camada, EstadoCamada.RODANDO, "concluir")
        return self._emitir(TipoEvento.CAMADA_PRONTA, self._versao(camada, conteudo), AGENTE, agora, camada=camada)

    def aprovar_camada(self, camada: int, *, autor: str, agora: datetime) -> list[Evento]:
        self._exigir(camada, EstadoCamada.EM_REVISAO, "aprovar")
        pendentes = self._estado.pendencias_do_gate(camada)
        if pendentes:
            raise TransicaoInvalida(f"faltam decisões nas regras {', '.join(pendentes)}")
        versao = self._estado.versao_atual(camada)
        conteudo = {
            "versao": versao.numero,
            "hash": versao.hash,
            "regras_aprovadas": self._estado.aprovaveis_em_lote(camada),
        }
        novos = self._emitir(TipoEvento.CAMADA_APROVADA, conteudo, autor, agora, camada=camada)
        if camada == NUMERO_DE_CAMADAS - 1:
            novos += self._emitir(TipoEvento.EXECUCAO_CONCLUIDA, {}, autor, agora, camada=None)
        return novos

    def ajustar_camada(
        self, camada: int, *, pedido: str, conteudo: Mapping[str, Any], autor: str, agora: datetime
    ) -> list[Evento]:
        self._exigir(camada, EstadoCamada.EM_REVISAO, "ajustar")
        dados = {"pedido": pedido, **self._versao(camada, conteudo)}
        return self._emitir(TipoEvento.CAMADA_AJUSTADA, dados, autor, agora, camada=camada)

    def gerar_de_novo(
        self, camada: int, *, conteudo: Mapping[str, Any], autor: str, agora: datetime
    ) -> list[Evento]:
        """Conteúdo igual ao atual não cria versão: a estrutura se mostrou estável."""
        self._exigir(camada, EstadoCamada.EM_REVISAO, "gerar de novo")
        atual = self._estado.versao_atual(camada)
        if hash_de(conteudo) == atual.hash:
            dados = {"nova": False, "versao": atual.numero, "hash": atual.hash}
        else:
            dados = {"nova": True, **self._versao(camada, conteudo)}
        return self._emitir(TipoEvento.CAMADA_GERADA_DE_NOVO, dados, autor, agora, camada=camada)

    # ------------------------------------------------------------ regras e sugestões

    def decidir_regra(
        self, regra: str, decisao: DecisaoRegra, *, autor: str, agora: datetime, texto: str | None = None
    ) -> list[Evento]:
        r = self._estado.regras.get(regra)
        if r is None:
            raise TransicaoInvalida(f"regra {regra} não existe")
        self._exigir(r.camada, EstadoCamada.EM_REVISAO, "decidir regras")
        if r.status is not StatusRegra.PENDENTE:
            raise TransicaoInvalida(f"regra {regra} está {r.status.value} e não aceita decisão")
        dados: dict[str, Any] = {"regra": regra, "decisao": decisao.value}
        if decisao is DecisaoRegra.CORRIGIR:
            if not texto or not texto.strip():
                raise TransicaoInvalida("corrigir uma regra exige o texto novo")
            dados["texto"] = texto.strip()
        return self._emitir(TipoEvento.REGRA_DECIDIDA, dados, autor, agora, camada=r.camada)

    def aprovar_regras_em_lote(self, *, autor: str, agora: datetime) -> list[Evento]:
        camada = self._camada_em_revisao()
        regras = self._estado.aprovaveis_em_lote(camada)
        if not regras:
            raise TransicaoInvalida("não há regras pendentes de confiança alta")
        return self._emitir(TipoEvento.REGRAS_APROVADAS_EM_LOTE, {"regras": regras}, autor, agora, camada=camada)

    def decidir_sugestao(self, sugestao: str, *, guardar: bool, autor: str, agora: datetime) -> list[Evento]:
        if sugestao not in self._estado.sugestoes:
            raise TransicaoInvalida(f"sugestão {sugestao} não existe")
        if self._estado.sugestoes[sugestao] is not None:
            raise TransicaoInvalida(f"sugestão {sugestao} já foi decidida")
        dados = {"sugestao": sugestao, "decisao": "guardada" if guardar else "descartada"}
        return self._emitir(
            TipoEvento.SUGESTAO_DECIDIDA, dados, autor, agora, camada=self._estado.origem_das_sugestoes[sugestao]
        )

    # ------------------------------------------------------------ narrativa

    def registrar(
        self,
        tipo: TipoEvento,
        conteudo: Mapping[str, Any],
        *,
        agora: datetime,
        autor: str = AGENTE,
        camada: int | None = None,
    ) -> list[Evento]:
        """Falas, ferramentas, sugestões, incertezas e perguntas: não mudam o estado das camadas."""
        if tipo not in TIPOS_LIVRES:
            raise TransicaoInvalida(f"{tipo.value} só é emitido pelo comando próprio")
        if camada is None:
            camada = self._estado.camada_ativa()
        return self._emitir(tipo, conteudo, autor, agora, camada=camada)

    # ------------------------------------------------------------ apoio

    def _camada(self, camada: int) -> EstadoCamada:
        if camada not in self._estado.camadas:
            raise TransicaoInvalida(f"camada {camada} não existe")
        return self._estado.camadas[camada]

    def _exigir(self, camada: int, esperado: EstadoCamada, acao: str) -> None:
        atual = self._camada(camada)
        if atual is not esperado:
            raise TransicaoInvalida(f"não dá para {acao} a camada {camada}: ela está {atual.value}")

    def _camada_em_revisao(self) -> int:
        ativa = self._estado.camada_ativa()
        if ativa is None or self._estado.camadas[ativa] is not EstadoCamada.EM_REVISAO:
            raise TransicaoInvalida("nenhuma camada em revisão")
        return ativa

    def _versao(self, camada: int, conteudo: Mapping[str, Any]) -> dict[str, Any]:
        atual = self._estado.versao_atual(camada)
        return {
            "versao": atual.numero + 1 if atual else 1,
            "hash": hash_de(conteudo),
            "conteudo": copy.deepcopy(dict(conteudo)),
        }

    def _emitir(
        self,
        tipo: TipoEvento,
        conteudo: Mapping[str, Any],
        autor: str,
        agora: datetime,
        *,
        camada: int | None,
        tentativa: int | None = None,
    ) -> list[Evento]:
        if tentativa is None:
            tentativa = self._estado.tentativas.get(camada, 1) if camada is not None else 1
        evento = Evento(
            execucao_id=self._estado.execucao_id,
            seq=self._estado.ultimo_seq + 1,
            tipo=tipo,
            autor=autor,
            quando=agora,
            conteudo=copy.deepcopy(dict(conteudo)),
            camada=camada,
            tentativa=tentativa,
        )
        self._estado.aplicar(evento)
        self._eventos.append(evento)
        return [evento]
