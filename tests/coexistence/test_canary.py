"""Testes de canary determinístico (RF5/RNF4)."""

from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.domain.coexistence.models import Backend, RoutingStrategy

OP = "calcular-tarifa"


def _canary(percent: int) -> CoexistenceContainer:
    c = CoexistenceContainer()
    c.set_strategy.execute(OP, RoutingStrategy.canary(percent))
    return c


def test_same_request_same_route() -> None:
    a = _canary(50).route.execute(OP, {"base": 123}).served_by
    b = _canary(50).route.execute(OP, {"base": 123}).served_by
    assert a == b  # determinístico entre instâncias/execuções


def test_canary_zero_is_always_legacy() -> None:
    c = _canary(0)
    for base in range(20):
        assert c.route.execute(OP, {"base": base}).served_by is Backend.LEGACY


def test_canary_hundred_is_always_modern() -> None:
    c = _canary(100)
    for base in range(20):
        assert c.route.execute(OP, {"base": base}).served_by is Backend.MODERN


def test_canary_splits_traffic_around_percent() -> None:
    c = _canary(50)
    modern = sum(
        1 for base in range(200) if c.route.execute(OP, {"base": base}).served_by is Backend.MODERN
    )
    assert 60 < modern < 140  # ~50% com folga estatística
