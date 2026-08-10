"""Testes do value object de rastreabilidade (RNF2)."""

import pytest

from legacyaas.domain.model.ir import SourceCitation


def test_valid_citation_is_accepted() -> None:
    c = SourceCitation(unit="PGM01.cbl", start_line=10, end_line=20)
    assert c.start_line == 10 and c.end_line == 20


def test_citation_requires_non_empty_unit() -> None:
    with pytest.raises(ValueError):
        SourceCitation(unit="  ", start_line=1, end_line=2)


def test_citation_rejects_non_positive_lines() -> None:
    with pytest.raises(ValueError):
        SourceCitation(unit="x", start_line=0, end_line=2)


def test_citation_rejects_inverted_range() -> None:
    with pytest.raises(ValueError):
        SourceCitation(unit="x", start_line=30, end_line=10)
