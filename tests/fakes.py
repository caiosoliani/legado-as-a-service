"""Adaptadores fake para os testes (não dependem de ANTLR nem da API da Anthropic)."""

from __future__ import annotations

from typing import Mapping

from legacyaas.domain.model.ir import CanonicalModel, SourceUnit
from legacyaas.domain.model.project import SourceProject
from legacyaas.domain.model.rules import BusinessRuleCandidate


class FakeLanguageProvider:
    """LanguageProvider mínimo: normaliza qualquer arquivo em uma SourceUnit."""

    def __init__(self, language: str = "fake") -> None:
        self._language = language

    def supports(self, project: SourceProject) -> bool:
        return True

    def parse(self, project: SourceProject) -> CanonicalModel:
        units = tuple(
            SourceUnit(
                name=f.name,
                language=self._language,
                line_count=f.content.count("\n") + 1,
            )
            for f in project.files
        )
        return CanonicalModel(project_id=project.id, units=units)


class FakeRuleInterpreter:
    """RuleInterpreter determinístico para testes."""

    def __init__(self, candidates: list[BusinessRuleCandidate]) -> None:
        self._candidates = candidates

    def interpret(
        self, model: CanonicalModel, sources: Mapping[str, str]
    ) -> list[BusinessRuleCandidate]:
        return list(self._candidates)
