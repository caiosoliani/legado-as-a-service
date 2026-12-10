"""Eventos da jornada (spec da Fase 1, seção 4.1).

Tudo o que acontece numa execução é um evento, gravado em ordem. O estado que a
tela mostra é a soma desses eventos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping
from uuid import UUID

AGENTE = "agente"
"""Autor dos eventos produzidos pelo provedor da jornada, e não por uma pessoa."""


class TipoEvento(str, Enum):
    EXECUCAO_INICIADA = "execucao_iniciada"
    CAMADA_INICIADA = "camada_iniciada"
    AGENTE_DISSE = "agente_disse"
    AGENTE_PENSOU = "agente_pensou"
    FERRAMENTA = "ferramenta"
    SUGESTAO = "sugestao"
    INCERTEZA = "incerteza"
    CAMADA_PRONTA = "camada_pronta"
    CAMADA_APROVADA = "camada_aprovada"
    CAMADA_AJUSTADA = "camada_ajustada"
    CAMADA_GERADA_DE_NOVO = "camada_gerada_de_novo"
    REGRA_DECIDIDA = "regra_decidida"
    REGRAS_APROVADAS_EM_LOTE = "regras_aprovadas_em_lote"
    SUGESTAO_DECIDIDA = "sugestao_decidida"
    PERGUNTA = "pergunta"
    RESPOSTA = "resposta"
    PERGUNTA_ESPECIALISTA = "pergunta_especialista"
    CONVIVENCIA_GERADA = "convivencia_gerada"
    EXECUCAO_CONCLUIDA = "execucao_concluida"


TIPOS_LIVRES = frozenset(
    {
        TipoEvento.AGENTE_DISSE,
        TipoEvento.AGENTE_PENSOU,
        TipoEvento.FERRAMENTA,
        TipoEvento.SUGESTAO,
        TipoEvento.INCERTEZA,
        TipoEvento.PERGUNTA,
        TipoEvento.RESPOSTA,
        TipoEvento.PERGUNTA_ESPECIALISTA,
        TipoEvento.CONVIVENCIA_GERADA,
    }
)
"""Tipos que podem ser registrados a qualquer momento, sem regra de transição."""


@dataclass(frozen=True)
class Evento:
    execucao_id: UUID
    seq: int
    tipo: TipoEvento
    autor: str
    quando: datetime
    conteudo: Mapping[str, Any] = field(default_factory=dict)
    camada: int | None = None
    tentativa: int = 1
