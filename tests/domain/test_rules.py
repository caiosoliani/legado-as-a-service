"""Testes de comportamento de BusinessRule e RuleSet (RF3/RF4/RF6)."""

from uuid import uuid4

import pytest

from legacyaas.domain.model.ir import SourceCitation
from legacyaas.domain.model.rules import (
    BusinessRule,
    BusinessRuleCandidate,
    RuleSet,
    RuleType,
    ValidationStatus,
)


def _candidate(statement: str, confidence: float = 0.9) -> BusinessRuleCandidate:
    return BusinessRuleCandidate(
        statement=statement,
        rule_type=RuleType.VALIDATION,
        citation=SourceCitation(unit="PGM01.cbl", start_line=10, end_line=15),
        confidence=confidence,
    )


def test_candidate_rejects_empty_statement() -> None:
    with pytest.raises(ValueError):
        _candidate("   ")


def test_candidate_rejects_confidence_out_of_range() -> None:
    with pytest.raises(ValueError):
        _candidate("regra", confidence=1.5)


def test_rule_starts_pending_and_transitions() -> None:
    rule = BusinessRule.from_candidate(_candidate("Saldo não pode ser negativo"))
    assert rule.status is ValidationStatus.PENDING
    rule.approve()
    assert rule.status is ValidationStatus.APPROVED
    rule.reject()
    assert rule.status is ValidationStatus.REJECTED


def test_rule_edit_changes_statement_and_marks_edited() -> None:
    rule = BusinessRule.from_candidate(_candidate("texto original"))
    rule.edit("texto revisado pelo especialista")
    assert rule.statement == "texto revisado pelo especialista"
    assert rule.status is ValidationStatus.EDITED


def test_rule_edit_rejects_empty() -> None:
    rule = BusinessRule.from_candidate(_candidate("x"))
    with pytest.raises(ValueError):
        rule.edit("   ")


def test_ruleset_deduplicates_by_normalized_statement() -> None:
    rs = RuleSet(project_id=uuid4())
    assert rs.add_candidate(_candidate("Saldo não pode ser negativo")) is True
    # Mesma regra com espaçamento/caixa diferente = duplicata.
    assert rs.add_candidate(_candidate("  SALDO   não  pode ser NEGATIVO ")) is False
    assert len(rs.rules) == 1


def test_ruleset_status_filters() -> None:
    rs = RuleSet(project_id=uuid4())
    rs.add_candidate(_candidate("regra A"))
    rs.add_candidate(_candidate("regra B"))
    rs.rules[0].approve()
    assert len(rs.approved) == 1
    assert len(rs.pending) == 1
