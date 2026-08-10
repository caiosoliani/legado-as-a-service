"""Composition root do Módulo B (Convivência).

Monta os casos de uso com a wiring GRATUITA: legado simulado + implementação
moderna escrita à mão + comparador tolerante. Semeia a operação 'calcular-tarifa'
ligada à regra extraída pelo Módulo A, fechando o ciclo A→B.
"""

from __future__ import annotations

from legacyaas.adapters.outbound.coexistence.comparator import TolerantResultComparator
from legacyaas.adapters.outbound.coexistence.memory import (
    InMemoryDivergenceLedger,
    InMemoryOperationRepository,
)
from legacyaas.adapters.outbound.legacy.simulated_backend import SimulatedLegacyBackend
from legacyaas.adapters.outbound.modern.tarifa import ModernTarifaImplementation
from legacyaas.application.use_cases.coexistence import (
    GetParityReport,
    RegisterOperation,
    RouteOperation,
    SetRoutingStrategy,
)
from legacyaas.domain.coexistence.ports import (
    LegacyBackend,
    ModernImplementation,
    ResultComparator,
)


class CoexistenceContainer:
    def __init__(
        self,
        legacy: LegacyBackend | None = None,
        modern: ModernImplementation | None = None,
        comparator: ResultComparator | None = None,
        cutover_threshold: int = 10,
    ) -> None:
        self.operations = InMemoryOperationRepository()
        self.ledger = InMemoryDivergenceLedger()
        self.legacy = legacy or SimulatedLegacyBackend()
        self.modern = modern or ModernTarifaImplementation()
        self.comparator = comparator or TolerantResultComparator()

        self.register = RegisterOperation(self.operations)
        self.set_strategy = SetRoutingStrategy(self.operations)
        self.route = RouteOperation(
            self.operations, self.legacy, self.modern, self.comparator, self.ledger
        )
        self.get_parity = GetParityReport(self.operations, self.ledger, cutover_threshold)

        self._seed()

    def _seed(self) -> None:
        # Operação real ligada à regra do Módulo A (rastreabilidade B→A).
        self.register.execute(
            operation_id="calcular-tarifa",
            description="Cálculo de tarifa: base * 1.05 (acréscimo de 5%).",
            rule_refs=("TARIFA.cbl:15 — Calcula WS-TARIFA como WS-BASE * 1.05",),
        )
