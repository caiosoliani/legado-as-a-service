"""Container de injeção de dependências (composition root).

É o ÚNICO lugar que conhece as implementações concretas e as amarra ao caso de
uso. Por padrão, usa a wiring GRATUITA (parser COBOL + interpretador heurístico).
Trocar para o adaptador Claude (pago) seria só passar outro `interpreter` aqui —
nenhuma outra camada muda. É o agnosticismo/Clean Architecture na prática.
"""

from __future__ import annotations

from uuid import UUID

from legacyaas.adapters.outbound.parsers.cobol.cobol_provider import CobolLanguageProvider
from legacyaas.adapters.outbound.persistence.memory import (
    InMemoryProjectRepository,
    InMemoryRuleSetRepository,
)
from legacyaas.adapters.outbound.rendering.composite_renderer import CompositeArtifactRenderer
from legacyaas.adapters.outbound.rendering.html_renderer import HtmlArtifactRenderer
from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.adapters.outbound.rules.heuristic_interpreter import HeuristicRuleInterpreter
from legacyaas.adapters.outbound.security.regex_redactor import RegexSecretRedactor
from legacyaas.application.use_cases.extract_rules import ExtractRules, ExtractRulesResult
from legacyaas.domain.model.artifact import Artifact
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.rules import BusinessRule, RuleSet
from legacyaas.domain.ports import RuleInterpreter


class Container:
    def __init__(self, interpreter: RuleInterpreter | None = None) -> None:
        self.projects = InMemoryProjectRepository()
        self.rule_sets = InMemoryRuleSetRepository()
        self.language_provider = CobolLanguageProvider()
        self.redactor = RegexSecretRedactor()
        self.interpreter: RuleInterpreter = interpreter or HeuristicRuleInterpreter()
        # Gera Markdown + diagramas Mermaid + relatório HTML de uma vez.
        self.renderer = CompositeArtifactRenderer(MermaidRenderer(), HtmlArtifactRenderer())

        # Stores de leitura populados após cada extração (para os GETs da API).
        self._models: dict[UUID, CanonicalModel] = {}
        self._artifacts: dict[UUID, list[Artifact]] = {}
        self._artifact_index: dict[UUID, Artifact] = {}

        self.extract_rules = ExtractRules(
            projects=self.projects,
            rule_sets=self.rule_sets,
            language_provider=self.language_provider,
            redactor=self.redactor,
            interpreter=self.interpreter,
            renderer=self.renderer,
        )

    def record_extraction(self, project_id: UUID, result: ExtractRulesResult) -> None:
        self._models[project_id] = result.model
        self._artifacts[project_id] = result.artifacts
        for artifact in result.artifacts:
            self._artifact_index[artifact.id] = artifact

    def model_for(self, project_id: UUID) -> CanonicalModel | None:
        return self._models.get(project_id)

    def artifacts_for(self, project_id: UUID) -> list[Artifact] | None:
        return self._artifacts.get(project_id)

    def artifact(self, artifact_id: UUID) -> Artifact | None:
        return self._artifact_index.get(artifact_id)

    def find_rule(self, rule_id: UUID) -> tuple[RuleSet, BusinessRule] | None:
        for rule_set in self.rule_sets.all():
            rule = rule_set.get(rule_id)
            if rule is not None:
                return rule_set, rule
        return None
