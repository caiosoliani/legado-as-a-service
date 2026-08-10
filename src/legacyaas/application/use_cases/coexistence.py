"""Casos de uso do Módulo B (Convivência): roteamento, estratégia e paridade.

Orquestram apenas ports do contexto de convivência. O roteamento SHADOW é o
coração do 'risco zero': roda ambos, compara, registra a divergência e retorna
sempre o legado (fonte da verdade) — a falha do moderno nunca vaza ao cliente.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

from legacyaas.application.errors import OperationNotFound
from legacyaas.domain.coexistence.models import (
    Backend,
    Divergence,
    ExecutionOutcome,
    Operation,
    ParityReport,
    RoutingKind,
    RoutingStrategy,
)
from legacyaas.domain.coexistence.ports import (
    DivergenceLedger,
    LegacyBackend,
    ModernImplementation,
    OperationRepository,
    ResultComparator,
)


def _canary_bucket(request: Mapping[str, Any]) -> int:
    """Bucket determinístico 0..99 a partir do request (reprodutível — RNF4)."""
    canonical = json.dumps(request, sort_keys=True, default=str, ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return int(digest, 16) % 100


class RegisterOperation:
    def __init__(self, operations: OperationRepository) -> None:
        self._operations = operations

    def execute(
        self,
        operation_id: str,
        description: str,
        rule_refs: tuple[str, ...] = (),
        strategy: RoutingStrategy | None = None,
    ) -> Operation:
        operation = Operation(
            id=operation_id,
            description=description,
            rule_refs=rule_refs,
            strategy=strategy or RoutingStrategy.legacy_only(),
        )
        self._operations.save(operation)
        return operation


class SetRoutingStrategy:
    def __init__(self, operations: OperationRepository) -> None:
        self._operations = operations

    def execute(self, operation_id: str, strategy: RoutingStrategy) -> Operation:
        operation = self._operations.get(operation_id)
        if operation is None:
            raise OperationNotFound(operation_id)
        operation.set_strategy(strategy)
        self._operations.save(operation)
        return operation


class RouteOperation:
    def __init__(
        self,
        operations: OperationRepository,
        legacy: LegacyBackend,
        modern: ModernImplementation,
        comparator: ResultComparator,
        ledger: DivergenceLedger,
    ) -> None:
        self._operations = operations
        self._legacy = legacy
        self._modern = modern
        self._comparator = comparator
        self._ledger = ledger

    def execute(self, operation_id: str, request: Mapping[str, Any]) -> ExecutionOutcome:
        operation = self._operations.get(operation_id)
        if operation is None:
            raise OperationNotFound(operation_id)

        kind = operation.strategy.kind

        if kind is RoutingKind.LEGACY_ONLY:
            return self._served(operation_id, Backend.LEGACY, self._legacy.invoke(operation_id, request))

        if kind is RoutingKind.MODERN_ONLY:
            return self._served(operation_id, Backend.MODERN, self._modern.invoke(operation_id, request))

        if kind is RoutingKind.CANARY:
            if _canary_bucket(request) < operation.strategy.canary_percent:
                return self._served(operation_id, Backend.MODERN, self._modern.invoke(operation_id, request))
            return self._served(operation_id, Backend.LEGACY, self._legacy.invoke(operation_id, request))

        # SHADOW: legado é a fonte da verdade; o moderno roda em paralelo, protegido.
        legacy_response = self._legacy.invoke(operation_id, request)
        modern_response: dict[str, Any] | None = None
        divergence: Divergence | None = None
        try:
            modern_response = self._modern.invoke(operation_id, request)
            diff = self._comparator.compare(legacy_response, modern_response)
            if diff is not None:
                divergence = Divergence(operation_id, dict(request), legacy_response, modern_response, diff)
        except Exception as exc:  # falha do moderno NUNCA quebra a chamada (RNF3)
            divergence = Divergence(
                operation_id, dict(request), legacy_response, None, f"moderno lançou exceção: {exc}"
            )
        self._ledger.record_comparison(operation_id, divergence)
        return ExecutionOutcome(
            operation_id=operation_id,
            served_by=Backend.LEGACY,
            response=legacy_response,
            modern_response=modern_response,
            divergence=divergence,
        )

    @staticmethod
    def _served(operation_id: str, backend: Backend, response: dict[str, Any]) -> ExecutionOutcome:
        return ExecutionOutcome(operation_id=operation_id, served_by=backend, response=response)


class GetParityReport:
    def __init__(self, operations: OperationRepository, ledger: DivergenceLedger, threshold: int) -> None:
        self._operations = operations
        self._ledger = ledger
        self._threshold = threshold

    def execute(self, operation_id: str) -> ParityReport:
        if self._operations.get(operation_id) is None:
            raise OperationNotFound(operation_id)
        total, divergences = self._ledger.totals_for(operation_id)
        return ParityReport(
            operation_id=operation_id,
            total=total,
            divergences=divergences,
            threshold=self._threshold,
        )
