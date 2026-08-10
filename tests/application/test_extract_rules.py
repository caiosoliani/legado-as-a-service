"""Testes do pipeline ExtrairRegras — o 'walking skeleton' ponta a ponta."""

from typing import Mapping

import pytest

from legacyaas.adapters.outbound.persistence.memory import (
    InMemoryProjectRepository,
    InMemoryRuleSetRepository,
)
from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.adapters.outbound.security.regex_redactor import RegexSecretRedactor
from legacyaas.application.errors import ProjectNotFound, UnsupportedLanguage
from legacyaas.application.use_cases.extract_rules import ExtractRules
from legacyaas.domain.model.artifact import ArtifactKind
from legacyaas.domain.model.ir import CanonicalModel, SourceCitation
from legacyaas.domain.model.project import ProjectStatus, SourceFile, SourceProject
from legacyaas.domain.model.rules import BusinessRuleCandidate, RuleType
from tests.fakes import FakeLanguageProvider


class SpyInterpreter:
    """Registra as fontes recebidas, para provar que chegaram redigidas."""

    def __init__(self, candidates: list[BusinessRuleCandidate]) -> None:
        self._candidates = candidates
        self.received_sources: Mapping[str, str] | None = None

    def interpret(self, model: CanonicalModel, sources: Mapping[str, str]):
        self.received_sources = sources
        return list(self._candidates)


class RejectingProvider:
    def supports(self, project: SourceProject) -> bool:
        return False

    def parse(self, project: SourceProject) -> CanonicalModel:  # pragma: no cover
        raise AssertionError("não deveria ser chamado")


def _candidates() -> list[BusinessRuleCandidate]:
    cite = SourceCitation(unit="PGM01.cbl", start_line=10, end_line=15)
    return [
        BusinessRuleCandidate("Saldo não pode ser negativo", RuleType.VALIDATION, cite, confidence=0.9),
        BusinessRuleCandidate("Tarifa = base * 1.05", RuleType.CALCULATION, cite, confidence=0.8),
        BusinessRuleCandidate("Saldo não pode ser negativo", RuleType.VALIDATION, cite, confidence=0.7),
    ]


def _project() -> SourceProject:
    return SourceProject(
        name="core-bancario",
        files=[SourceFile(name="PGM01.cbl", content="05 DB-PASSWORD VALUE 'S3nh4'.")],
    )


def _build(project: SourceProject, interpreter, provider=None):
    projects = InMemoryProjectRepository()
    rule_sets = InMemoryRuleSetRepository()
    projects.save(project)
    use_case = ExtractRules(
        projects=projects,
        rule_sets=rule_sets,
        language_provider=provider or FakeLanguageProvider("fake"),
        redactor=RegexSecretRedactor(),
        interpreter=interpreter,
        renderer=MermaidRenderer(),
    )
    return use_case, projects, rule_sets


def test_pipeline_produces_ruleset_and_artifacts() -> None:
    project = _project()
    use_case, _, rule_sets = _build(project, SpyInterpreter(_candidates()))

    result = use_case.execute(project.id)

    # Deduplicou a regra repetida (3 candidatas -> 2 regras).
    assert len(result.rule_set.rules) == 2
    # Persistiu o RuleSet.
    assert rule_sets.get_by_project(project.id) is not None
    # Gerou os 3 artefatos previstos na spec (RF5).
    kinds = {a.kind for a in result.artifacts}
    assert kinds == {
        ArtifactKind.FUNCTIONAL_DOC,
        ArtifactKind.FLOW_DIAGRAM,
        ArtifactKind.DEPENDENCY_DIAGRAM,
    }


def test_secrets_are_redacted_before_reaching_the_llm() -> None:
    project = _project()
    spy = SpyInterpreter(_candidates())
    use_case, _, _ = _build(project, spy)

    use_case.execute(project.id)

    assert spy.received_sources is not None
    joined = "".join(spy.received_sources.values())
    assert "S3nh4" not in joined  # segredo não vazou
    assert "[REDACTED_SECRET]" in joined


def test_project_reaches_completed_status() -> None:
    project = _project()
    use_case, projects, _ = _build(project, SpyInterpreter(_candidates()))

    use_case.execute(project.id)

    assert projects.get(project.id).status is ProjectStatus.COMPLETED


def test_unknown_project_raises() -> None:
    project = _project()
    use_case, _, _ = _build(project, SpyInterpreter(_candidates()))
    from uuid import uuid4

    with pytest.raises(ProjectNotFound):
        use_case.execute(uuid4())


def test_unsupported_language_raises() -> None:
    project = _project()
    use_case, _, _ = _build(project, SpyInterpreter([]), provider=RejectingProvider())

    with pytest.raises(UnsupportedLanguage):
        use_case.execute(project.id)
