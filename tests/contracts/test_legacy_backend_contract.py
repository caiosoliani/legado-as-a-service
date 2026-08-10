"""Contrato reutilizável para QUALQUER LegacyBackend (simulador hoje, mainframe amanhã)."""

from __future__ import annotations

from legacyaas.adapters.outbound.legacy.simulated_backend import SimulatedLegacyBackend
from legacyaas.domain.coexistence.ports import LegacyBackend


class LegacyBackendContract:
    def backend(self) -> LegacyBackend:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def known_operation(self) -> tuple[str, dict]:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def test_satisfies_protocol(self) -> None:
        assert isinstance(self.backend(), LegacyBackend)

    def test_invoke_returns_dict(self) -> None:
        op, req = self.known_operation()
        assert isinstance(self.backend().invoke(op, req), dict)

    def test_invoke_is_deterministic(self) -> None:
        op, req = self.known_operation()
        assert self.backend().invoke(op, req) == self.backend().invoke(op, req)


class TestSimulatedLegacyBackend(LegacyBackendContract):
    def backend(self) -> LegacyBackend:
        return SimulatedLegacyBackend()

    def known_operation(self) -> tuple[str, dict]:
        return "calcular-tarifa", {"base": 100}
