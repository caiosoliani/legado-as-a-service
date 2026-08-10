"""Caso de uso ExtrairRegras — o pipeline central do Módulo A.

Orquestra os ports (nunca implementações concretas). O fluxo espelha a spec:
    ingestão -> parse (IR) -> redação (RNF3) -> interpretação (IA)
             -> consolidação (RuleSet) -> renderização (artefatos)

A camada de aplicação não conhece COBOL, Claude ou Mermaid — só os contratos.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from legacyaas.application.errors import ProjectNotFound, UnsupportedLanguage
from legacyaas.domain.model.artifact import Artifact
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.project import ProjectStatus
from legacyaas.domain.model.rules import RuleSet
from legacyaas.domain.ports import (
    ArtifactRenderer,
    LanguageProvider,
    ProjectRepository,
    RuleInterpreter,
    RuleSetRepository,
    SecretRedactor,
)


@dataclass(frozen=True)
class ExtractRulesResult:
    rule_set: RuleSet
    artifacts: list[Artifact]
    model: CanonicalModel


class ExtractRules:
    def __init__(
        self,
        projects: ProjectRepository,
        rule_sets: RuleSetRepository,
        language_provider: LanguageProvider,
        redactor: SecretRedactor,
        interpreter: RuleInterpreter,
        renderer: ArtifactRenderer,
    ) -> None:
        self._projects = projects
        self._rule_sets = rule_sets
        self._language_provider = language_provider
        self._redactor = redactor
        self._interpreter = interpreter
        self._renderer = renderer

    def execute(self, project_id: UUID) -> ExtractRulesResult:
        project = self._projects.get(project_id)
        if project is None:
            raise ProjectNotFound(project_id)
        if not self._language_provider.supports(project):
            project.transition_to(ProjectStatus.FAILED)
            self._projects.save(project)
            raise UnsupportedLanguage(project.name)

        try:
            # 1. Parse determinístico -> IR canônica.
            project.transition_to(ProjectStatus.PARSING)
            model = self._language_provider.parse(project)

            # 2. Redação de segredos/PII ANTES de qualquer envio ao LLM (RNF3).
            redacted = {
                name: self._redactor.redact(content)
                for name, content in project.sources().items()
            }

            # 3. Interpretação por IA -> candidatas com rastreabilidade.
            project.transition_to(ProjectStatus.EXTRACTING)
            candidates = self._interpreter.interpret(model, redacted)

            # 4. Consolidação (dedup) -> RuleSet auditável.
            rule_set = RuleSet(project_id=project.id)
            for candidate in candidates:
                rule_set.add_candidate(candidate)

            # 5. Renderização dos artefatos.
            project.transition_to(ProjectStatus.RENDERING)
            artifacts = self._renderer.render(rule_set, model)

            self._rule_sets.save(rule_set)
            project.transition_to(ProjectStatus.COMPLETED)
            self._projects.save(project)
            return ExtractRulesResult(rule_set=rule_set, artifacts=artifacts, model=model)
        except Exception:
            project.transition_to(ProjectStatus.FAILED)
            self._projects.save(project)
            raise
