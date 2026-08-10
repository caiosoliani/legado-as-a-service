"""Testes do comparador tolerante (paridade matemática)."""

from legacyaas.adapters.outbound.coexistence.comparator import TolerantResultComparator
from legacyaas.domain.coexistence.ports import ResultComparator


def test_satisfies_port() -> None:
    assert isinstance(TolerantResultComparator(), ResultComparator)


def test_equal_returns_none() -> None:
    assert TolerantResultComparator().compare({"tarifa": 105.0}, {"tarifa": 105.0}) is None


def test_float_noise_within_epsilon_is_equal() -> None:
    assert TolerantResultComparator().compare({"x": 1.0}, {"x": 1.0 + 1e-12}) is None


def test_cent_difference_is_detected() -> None:
    diff = TolerantResultComparator().compare({"tarifa": 105.00}, {"tarifa": 105.01})
    assert diff is not None and "tarifa" in diff


def test_missing_key_is_detected() -> None:
    assert TolerantResultComparator().compare({"a": 1}, {}) is not None
