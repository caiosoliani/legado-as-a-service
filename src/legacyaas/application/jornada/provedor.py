"""Porta do provedor da jornada (spec da Fase 1, seção 3).

A aplicação pede "rode a camada 2 desta execução" sem saber quem responde. Nesta
fase só existe o provedor de demonstração, que lê um roteiro; a partir da Fase 2,
um provedor ligado ao motor responde pelas camadas que já tiverem motor. A tela
nunca sabe qual dos dois está rodando.

O provedor não grava nada e não lê relógio. Ele devolve um `Resultado`: os passos
da narrativa (falas, pensamentos, ferramentas, sugestões, incertezas), cada um
com a pausa até o próximo, e, quando a camada muda, o conteúdo novo. Quem
transforma isso em eventos gravados é a aplicação.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, runtime_checkable

from legacyaas.domain.jornada.eventos import TIPOS_LIVRES, TipoEvento
from legacyaas.domain.jornada.jornada import EstadoJornada


@dataclass(frozen=True)
class Passo:
    """Um evento de narrativa ainda não gravado, e quanto esperar antes do próximo."""

    tipo: TipoEvento
    conteudo: Mapping[str, Any] = field(default_factory=dict)
    pausa_ms: int = 0

    def __post_init__(self) -> None:
        if self.tipo not in TIPOS_LIVRES:
            raise ValueError(f"o provedor não emite {self.tipo.value}: esse evento sai de um comando da jornada")
        if self.pausa_ms < 0:
            raise ValueError("pausa negativa")


@dataclass(frozen=True)
class Resultado:
    """O que o provedor devolve. `conteudo` é a versão nova da camada, ou None se nada mudou."""

    passos: tuple[Passo, ...] = ()
    conteudo: Mapping[str, Any] | None = None


@runtime_checkable
class ProvedorDaJornada(Protocol):
    modo: str
    """Como a execução é gravada: "demonstracao" ou, a partir da Fase 2, "motor"."""

    def fonte(self) -> Mapping[str, Any]:
        """Nome, árvore de arquivos e trechos de código que a tela mostra."""
        ...

    def rodar_camada(self, estado: EstadoJornada, camada: int) -> Resultado:
        """Narrativa da camada e o conteúdo da primeira versão dela."""
        ...

    def ajustar(self, estado: EstadoJornada, camada: int, pedido: str) -> Resultado:
        """Aplica um pedido de ajuste à versão atual. Sem `conteudo`, nada muda."""
        ...

    def gerar_de_novo(self, estado: EstadoJornada, camada: int) -> Resultado: ...

    def responder(self, estado: EstadoJornada, pergunta: str) -> Resultado: ...

    def reagir_a_correcao(self, estado: EstadoJornada, regra: str) -> Resultado:
        """O que o agente faz depois que uma pessoa corrige o texto de uma regra."""
        ...

    def gerar_convivencia(self, estado: EstadoJornada) -> Resultado: ...

    def concluir(self, estado: EstadoJornada) -> Resultado:
        """Fala final, depois que a última camada é aprovada."""
        ...
