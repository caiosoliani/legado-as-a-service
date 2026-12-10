"""Auditoria com hash encadeado (spec da Fase 1, seção 4.3).

Cada decisão de uma pessoa vira um registro. O hash de um registro cobre o
registro inteiro e o hash do anterior: mudar, apagar ou reordenar qualquer
registro quebra a cadeia daquele ponto em diante.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Sequence
from uuid import UUID

from legacyaas.domain.jornada.canonico import hash_de, json_canonico, sha256
from legacyaas.domain.jornada.eventos import Evento, TipoEvento

HASH_INICIAL = "0" * 64

AUDITAVEIS = frozenset(
    {
        TipoEvento.CAMADA_APROVADA,
        TipoEvento.CAMADA_AJUSTADA,
        TipoEvento.CAMADA_GERADA_DE_NOVO,
        TipoEvento.REGRA_DECIDIDA,
        TipoEvento.REGRAS_APROVADAS_EM_LOTE,
        TipoEvento.SUGESTAO_DECIDIDA,
    }
)


@dataclass(frozen=True)
class RegistroAuditoria:
    execucao_id: UUID
    seq: int
    autor: str
    acao: str
    alvo: str
    hash_conteudo: str
    quando: datetime
    hash_anterior: str
    hash: str

    def calcular_hash(self) -> str:
        corpo = {
            "execucao": str(self.execucao_id),
            "seq": self.seq,
            "autor": self.autor,
            "acao": self.acao,
            "alvo": self.alvo,
            "hash_conteudo": self.hash_conteudo,
            "quando": self.quando.isoformat(),
        }
        return sha256(self.hash_anterior + json_canonico(corpo))

    @property
    def curto(self) -> str:
        """Os 6 primeiros caracteres, como a tela mostra (#a1b2c3)."""
        return self.hash[:6]


@dataclass(frozen=True)
class ResultadoVerificacao:
    integra: bool
    quebra_em: int | None = None
    """Posição (começando em 1) do primeiro registro que não confere."""


def _alvo(evento: Evento) -> str:
    c = evento.conteudo
    if evento.tipo is TipoEvento.REGRA_DECIDIDA:
        return c["regra"]
    if evento.tipo is TipoEvento.REGRAS_APROVADAS_EM_LOTE:
        return ", ".join(c["regras"])
    if evento.tipo is TipoEvento.SUGESTAO_DECIDIDA:
        return c["sugestao"]
    return f"camada {evento.camada}"


def _hash_conteudo(evento: Evento) -> str:
    """Nas camadas, o hash da versão; nas demais decisões, o hash do que foi decidido."""
    if "hash" in evento.conteudo:
        return evento.conteudo["hash"]
    return hash_de(evento.conteudo)


def proximo_registro(anterior: RegistroAuditoria | None, evento: Evento) -> RegistroAuditoria | None:
    """O registro que continua a cadeia, ou None se o evento não é auditável."""
    if evento.tipo not in AUDITAVEIS:
        return None
    sem_hash = RegistroAuditoria(
        execucao_id=evento.execucao_id,
        seq=anterior.seq + 1 if anterior else 1,
        autor=evento.autor,
        acao=evento.tipo.value,
        alvo=_alvo(evento),
        hash_conteudo=_hash_conteudo(evento),
        quando=evento.quando,
        hash_anterior=anterior.hash if anterior else HASH_INICIAL,
        hash="",
    )
    return RegistroAuditoria(**{**sem_hash.__dict__, "hash": sem_hash.calcular_hash()})


def auditar(eventos: Iterable[Evento]) -> list[RegistroAuditoria]:
    cadeia: list[RegistroAuditoria] = []
    for evento in eventos:
        registro = proximo_registro(cadeia[-1] if cadeia else None, evento)
        if registro:
            cadeia.append(registro)
    return cadeia


def verificar_cadeia(registros: Sequence[RegistroAuditoria]) -> ResultadoVerificacao:
    anterior = HASH_INICIAL
    for posicao, registro in enumerate(registros, start=1):
        if registro.seq != posicao or registro.hash_anterior != anterior or registro.hash != registro.calcular_hash():
            return ResultadoVerificacao(integra=False, quebra_em=posicao)
        anterior = registro.hash
    return ResultadoVerificacao(integra=True)
