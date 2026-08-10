"""Paridade da implementação moderna vs. legado (fidelidade à regra do Módulo A)."""

import pytest

from legacyaas.adapters.outbound.legacy.simulated_backend import SimulatedLegacyBackend
from legacyaas.adapters.outbound.modern.tarifa import ModernTarifaImplementation

OP = "calcular-tarifa"


@pytest.mark.parametrize("base", [0, 1, 100, 99.99, 12345.67, 0.1, 2500])
def test_modern_reproduces_legacy_exactly(base) -> None:
    legacy = SimulatedLegacyBackend().invoke(OP, {"base": base})
    modern = ModernTarifaImplementation().invoke(OP, {"base": base})
    assert legacy == modern, f"divergência em base={base}: {legacy} != {modern}"
