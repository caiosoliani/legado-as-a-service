"""Ports do contexto de Convivência (Arquitetura Hexagonal).

O legado é apenas um port: hoje um simulador gratuito, amanhã um conector real
de mainframe — sem que o núcleo saiba a diferença (RNF1).
"""

from __future__ import annotations

from typing import Any, Mapping, Protocol, runtime_checkable

from legacyaas.domain.coexistence.models import Divergence, Operation


@runtime_checkable
class LegacyBackend(Protocol):
    """O sistema legado (fonte da verdade). Simulado no MVP."""

    def invoke(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]: ...


@runtime_checkable
class ModernImplementation(Protocol):
    """A implementação moderna que substituirá o legado numa operação."""

    def invoke(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]: ...


@runtime_checkable
class ResultComparator(Protocol):
    """Compara respostas. Retorna None se equivalentes; senão, descrição do diff."""

    def compare(
        self, legacy: Mapping[str, Any], modern: Mapping[str, Any]
    ) -> str | None: ...


@runtime_checkable
class OperationRepository(Protocol):
    def save(self, operation: Operation) -> None: ...

    def get(self, operation_id: str) -> Operation | None: ...

    def all(self) -> list[Operation]: ...


@runtime_checkable
class DivergenceLedger(Protocol):
    """Registra o resultado de cada comparação em shadow (para o ParityReport)."""

    def record_comparison(self, operation_id: str, divergence: Divergence | None) -> None: ...

    def divergences_for(self, operation_id: str) -> list[Divergence]: ...

    def totals_for(self, operation_id: str) -> tuple[int, int]: ...  # (total, divergências)
