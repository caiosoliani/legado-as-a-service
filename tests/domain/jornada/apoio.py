"""Dados mínimos para os testes do domínio da jornada.

Os conteúdos imitam o formato das camadas, com nomes genéricos: o domínio não
pode depender do exemplo usado na demonstração.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from legacyaas.domain.jornada import DecisaoRegra, Jornada, TipoEvento

EXECUCAO = UUID("00000000-0000-0000-0000-000000000001")
ANA = "usuario-ana"
BETO = "usuario-beto"
_T0 = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)


def instante(minutos: int = 0) -> datetime:
    return _T0 + timedelta(minutes=minutos)


CAMADA_1_V1 = {
    "capacidades": [
        {"id": "VEN", "nome": "Vendas"},
        {"id": "IMP", "nome": "Impostos"},
        {"id": "EST", "nome": "Estoque"},
    ]
}

CAMADA_1_V2 = {
    "capacidades": [
        {"id": "VEN", "nome": "Vendas"},
        {"id": "IMP_A", "nome": "Imposto ativo"},
        {"id": "IMP_X", "nome": "Imposto extinto"},
        {"id": "EST", "nome": "Estoque", "risco": 3},
    ]
}

# Confianças escolhidas para cobrir os casos do gate: alta, baixa, conflito e inativa.
CAMADA_4 = {
    "regras": [
        {"id": "R-1", "confianca": 0.94},
        {"id": "R-2", "confianca": 0.91, "conflito_com": "R-3"},
        {"id": "R-3", "confianca": 0.89, "conflito_com": "R-2"},
        {"id": "R-4", "confianca": 0.87},
        {"id": "R-5", "confianca": 0.62},
        {"id": "R-6", "confianca": 0.93, "inativa": True},
        {"id": "R-7", "confianca": 0.95},
    ]
}

CONTEUDOS = {0: {"arquivos": 10}, 1: CAMADA_1_V1, 2: {"componentes": []}, 3: {"tabelas": []}, 4: CAMADA_4, 5: {"ondas": []}}


def nova_jornada() -> Jornada:
    return Jornada.iniciar(EXECUCAO, fonte="exemplo", modo="demonstracao", autor=ANA, agora=instante())


def rodar_camada(jornada: Jornada, n: int, minuto: int = 0) -> None:
    """Simula o provedor: inicia, narra, sugere, registra incerteza e conclui a camada."""
    jornada.iniciar_camada(n, agora=instante(minuto))
    jornada.registrar(TipoEvento.AGENTE_DISSE, {"texto": f"Analisando a camada {n}"}, agora=instante(minuto))
    jornada.registrar(TipoEvento.SUGESTAO, {"id": f"S{n}"}, agora=instante(minuto))
    jornada.registrar(TipoEvento.INCERTEZA, {"texto": f"Dúvida da camada {n}"}, agora=instante(minuto))
    jornada.concluir_camada(n, CONTEUDOS[n], agora=instante(minuto + 1))


def jornada_ate(n: int) -> Jornada:
    """Jornada com as camadas 0..n-1 aprovadas e a camada n em revisão."""
    jornada = nova_jornada()
    for camada in range(n + 1):
        rodar_camada(jornada, camada, minuto=camada * 10)
        if camada < n:
            for regra in jornada.estado.pendencias_do_gate(camada):
                jornada.decidir_regra(regra, DecisaoRegra.APROVAR, autor=ANA, agora=instante(camada * 10 + 1))
            jornada.aprovar_camada(camada, autor=ANA, agora=instante(camada * 10 + 2))
    return jornada
