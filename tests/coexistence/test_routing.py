"""Testes de roteamento por estratégia (RF2/RF3)."""

import pytest

from legacyaas.application.errors import OperationNotFound
from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.domain.coexistence.models import Backend, RoutingStrategy

OP = "calcular-tarifa"


def test_legacy_only_serves_legacy() -> None:
    c = CoexistenceContainer()
    c.set_strategy.execute(OP, RoutingStrategy.legacy_only())
    out = c.route.execute(OP, {"base": 100})
    assert out.served_by is Backend.LEGACY
    assert out.response["tarifa"] == 105.0


def test_modern_only_serves_modern() -> None:
    c = CoexistenceContainer()
    c.set_strategy.execute(OP, RoutingStrategy.modern_only())
    out = c.route.execute(OP, {"base": 100})
    assert out.served_by is Backend.MODERN
    assert out.response["tarifa"] == 105.0


def test_route_unknown_operation_raises() -> None:
    c = CoexistenceContainer()
    with pytest.raises(OperationNotFound):
        c.route.execute("inexistente", {})


def test_set_strategy_unknown_operation_raises() -> None:
    c = CoexistenceContainer()
    with pytest.raises(OperationNotFound):
        c.set_strategy.execute("inexistente", RoutingStrategy.shadow())
