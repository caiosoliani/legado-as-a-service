"""Testes de Shadow e Paridade — o coração do 'risco zero' (RF4/RF6/RNF3)."""

from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.domain.coexistence.models import Backend, Recommendation, RoutingStrategy
from tests.coexistence.fakes import DivergentModern, FailingModern

OP = "calcular-tarifa"


def _shadow(container: CoexistenceContainer) -> CoexistenceContainer:
    container.set_strategy.execute(OP, RoutingStrategy.shadow())
    return container


def test_shadow_returns_legacy_even_when_modern_diverges() -> None:
    c = _shadow(CoexistenceContainer(modern=DivergentModern()))
    out = c.route.execute(OP, {"base": 100})
    assert out.served_by is Backend.LEGACY
    assert out.response["tarifa"] == 105.0  # legado é a fonte da verdade
    assert out.divergence is not None


def test_shadow_records_divergence_in_ledger() -> None:
    c = _shadow(CoexistenceContainer(modern=DivergentModern()))
    c.route.execute(OP, {"base": 100})
    total, divergences = c.ledger.totals_for(OP)
    assert (total, divergences) == (1, 1)


def test_shadow_survives_modern_exception() -> None:
    c = _shadow(CoexistenceContainer(modern=FailingModern()))
    out = c.route.execute(OP, {"base": 100})  # não deve levantar
    assert out.served_by is Backend.LEGACY
    assert out.response["tarifa"] == 105.0
    assert out.divergence is not None
    assert out.divergence.modern_response is None


def test_parity_recommends_cutover_when_no_divergence() -> None:
    c = _shadow(CoexistenceContainer(cutover_threshold=5))
    for base in range(10):
        c.route.execute(OP, {"base": base})
    report = c.get_parity.execute(OP)
    assert report.divergences == 0
    assert report.parity_rate == 1.0
    assert report.recommendation is Recommendation.CUTOVER_SAFE


def test_parity_holds_on_divergence() -> None:
    c = _shadow(CoexistenceContainer(modern=DivergentModern(), cutover_threshold=3))
    for base in range(5):
        c.route.execute(OP, {"base": base})
    report = c.get_parity.execute(OP)
    assert report.recommendation is Recommendation.HOLD


def test_parity_insufficient_data_below_threshold() -> None:
    c = _shadow(CoexistenceContainer(cutover_threshold=100))
    c.route.execute(OP, {"base": 1})
    report = c.get_parity.execute(OP)
    assert report.recommendation is Recommendation.INSUFFICIENT_DATA
