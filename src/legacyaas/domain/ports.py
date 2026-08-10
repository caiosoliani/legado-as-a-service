"""Ports (interfaces) da Arquitetura Hexagonal.

Estes são os contratos que o núcleo define e os adaptadores implementam.
São `Protocol`s (tipagem estrutural): um adaptador não precisa herdar nada —
basta ter a forma certa. É aqui que o agnosticismo se materializa: trocar
COBOL por Delphi = fornecer outro `LanguageProvider`, sem tocar no núcleo.
"""

from __future__ import annotations

from typing import Mapping, Protocol, runtime_checkable

from legacyaas.domain.model.artifact import Artifact
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.project import SourceProject
from legacyaas.domain.model.rules import BusinessRuleCandidate, RuleSet


@runtime_checkable
class LanguageProvider(Protocol):
    """Normaliza uma linguagem legada para a IR canônica. Ponto de extensão."""

    def supports(self, project: SourceProject) -> bool: ...

    def parse(self, project: SourceProject) -> CanonicalModel: ...


@runtime_checkable
class RuleInterpreter(Protocol):
    """Interpreta a IR (via IA) em regras de negócio com rastreabilidade."""

    def interpret(
        self, model: CanonicalModel, sources: Mapping[str, str]
    ) -> list[BusinessRuleCandidate]: ...


@runtime_checkable
class ArtifactRenderer(Protocol):
    """Renderiza um RuleSet + IR em documentação viva e diagramas."""

    def render(self, rule_set: RuleSet, model: CanonicalModel) -> list[Artifact]: ...


@runtime_checkable
class SecretRedactor(Protocol):
    """Sanitiza trechos antes de enviá-los ao LLM (RNF3 — segurança)."""

    def redact(self, text: str) -> str: ...


@runtime_checkable
class ProjectRepository(Protocol):
    def save(self, project: SourceProject) -> None: ...

    def get(self, project_id) -> SourceProject | None: ...


@runtime_checkable
class RuleSetRepository(Protocol):
    def save(self, rule_set: RuleSet) -> None: ...

    def get_by_project(self, project_id) -> RuleSet | None: ...
