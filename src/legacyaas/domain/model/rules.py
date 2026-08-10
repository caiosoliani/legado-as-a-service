"""Regras de negócio extraídas e sua consolidação auditável (RF3/RF4/RF6)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID, uuid4

from legacyaas.domain.model.ir import SourceCitation


class RuleType(str, Enum):
    VALIDATION = "validation"
    CALCULATION = "calculation"
    DECISION = "decision"
    FLOW = "flow"


class ValidationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EDITED = "edited"


def _normalize(statement: str) -> str:
    """Normaliza para deduplicação: minúsculas + espaços colapsados."""
    return re.sub(r"\s+", " ", statement.strip().lower())


@dataclass(frozen=True)
class BusinessRuleCandidate:
    """Regra bruta proposta pelo `RuleInterpreter` (IA), ainda não consolidada."""

    statement: str
    rule_type: RuleType
    citation: SourceCitation
    conditions: tuple[str, ...] = ()
    actions: tuple[str, ...] = ()
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if not self.statement.strip():
            raise ValueError("statement da regra não pode ser vazio")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence deve estar em [0.0, 1.0]")


@dataclass
class BusinessRule:
    """Regra consolidada, com estado de validação humana (RF6)."""

    statement: str
    rule_type: RuleType
    citation: SourceCitation
    conditions: tuple[str, ...] = ()
    actions: tuple[str, ...] = ()
    confidence: float = 0.0
    status: ValidationStatus = ValidationStatus.PENDING
    id: UUID = field(default_factory=uuid4)

    @classmethod
    def from_candidate(cls, candidate: BusinessRuleCandidate) -> "BusinessRule":
        return cls(
            statement=candidate.statement,
            rule_type=candidate.rule_type,
            citation=candidate.citation,
            conditions=candidate.conditions,
            actions=candidate.actions,
            confidence=candidate.confidence,
        )

    def approve(self) -> None:
        self.status = ValidationStatus.APPROVED

    def reject(self) -> None:
        self.status = ValidationStatus.REJECTED

    def edit(self, new_statement: str) -> None:
        if not new_statement.strip():
            raise ValueError("statement editado não pode ser vazio")
        self.statement = new_statement
        self.status = ValidationStatus.EDITED


@dataclass
class RuleSet:
    """Agregado versionado de regras de um projeto (RF4)."""

    project_id: UUID
    version: int = 1
    rules: list[BusinessRule] = field(default_factory=list)

    def add_candidate(self, candidate: BusinessRuleCandidate) -> bool:
        """Adiciona uma regra evitando duplicatas. Retorna False se duplicada."""
        target = _normalize(candidate.statement)
        if any(_normalize(rule.statement) == target for rule in self.rules):
            return False
        self.rules.append(BusinessRule.from_candidate(candidate))
        return True

    def get(self, rule_id: UUID) -> BusinessRule | None:
        return next((r for r in self.rules if r.id == rule_id), None)

    @property
    def approved(self) -> list[BusinessRule]:
        return [r for r in self.rules if r.status == ValidationStatus.APPROVED]

    @property
    def pending(self) -> list[BusinessRule]:
        return [r for r in self.rules if r.status == ValidationStatus.PENDING]
