"""Repositórios in-memory do contexto de Convivência (MVP)."""

from __future__ import annotations

from collections import defaultdict

from legacyaas.domain.coexistence.models import Divergence, Operation


class InMemoryOperationRepository:
    def __init__(self) -> None:
        self._by_id: dict[str, Operation] = {}

    def save(self, operation: Operation) -> None:
        self._by_id[operation.id] = operation

    def get(self, operation_id: str) -> Operation | None:
        return self._by_id.get(operation_id)

    def all(self) -> list[Operation]:
        return list(self._by_id.values())


class InMemoryDivergenceLedger:
    def __init__(self) -> None:
        self._totals: dict[str, int] = defaultdict(int)
        self._divergences: dict[str, list[Divergence]] = defaultdict(list)

    def record_comparison(self, operation_id: str, divergence: Divergence | None) -> None:
        self._totals[operation_id] += 1
        if divergence is not None:
            self._divergences[operation_id].append(divergence)

    def divergences_for(self, operation_id: str) -> list[Divergence]:
        return list(self._divergences[operation_id])

    def totals_for(self, operation_id: str) -> tuple[int, int]:
        return self._totals[operation_id], len(self._divergences[operation_id])
