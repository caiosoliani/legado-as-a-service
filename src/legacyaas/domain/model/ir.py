"""Representação Intermediária Canônica (IR) — o contrato central do agnosticismo.

Qualquer linguagem legada (COBOL hoje; Delphi/RPG/Java amanhã) é normalizada
para ESTE modelo por um adaptador `LanguageProvider`. Nada aqui é específico de
COBOL: `SourceUnit.language` é um rótulo opaco produzido pelo adaptador, e o
núcleo nunca ramifica sobre o seu valor.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class SourceCitation:
    """Rastreabilidade obrigatória (RNF2): aponta para o trecho de origem."""

    unit: str
    start_line: int
    end_line: int

    def __post_init__(self) -> None:
        if not self.unit.strip():
            raise ValueError("citation.unit não pode ser vazio")
        if self.start_line < 1 or self.end_line < 1:
            raise ValueError("linhas de citação devem ser >= 1")
        if self.end_line < self.start_line:
            raise ValueError("end_line não pode ser menor que start_line")


@dataclass(frozen=True)
class DataElement:
    """Item de dado normalizado (independente de PIC/COPYBOOK/record)."""

    name: str
    canonical_type: str  # ex.: "integer", "decimal", "string", "date"
    length: int | None = None
    origin: SourceCitation | None = None


@dataclass(frozen=True)
class ControlFlowNode:
    """Nó de fluxo de controle canônico."""

    id: str
    label: str
    kind: str  # ex.: "unit", "decision", "io", "call"


@dataclass(frozen=True)
class Dependency:
    """Aresta de dependência entre nós (chamada, execução, uso de dado)."""

    source: str
    target: str
    kind: str  # ex.: "perform", "call", "data"


@dataclass(frozen=True)
class SourceUnit:
    """Unidade de código normalizada (um programa/parágrafo/módulo)."""

    name: str
    language: str  # rótulo opaco vindo do adaptador; o núcleo NÃO interpreta
    line_count: int


@dataclass(frozen=True)
class CanonicalModel:
    """IR completa de um projeto: language-neutral por construção."""

    project_id: UUID
    units: tuple[SourceUnit, ...]
    data_elements: tuple[DataElement, ...] = ()
    control_flow: tuple[ControlFlowNode, ...] = ()
    dependencies: tuple[Dependency, ...] = ()

    def source_for(self, node_id: str) -> ControlFlowNode | None:
        return next((n for n in self.control_flow if n.id == node_id), None)
