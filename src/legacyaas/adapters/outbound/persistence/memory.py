"""Repositórios em memória (MVP/testes). Trocáveis por Postgres etc. depois."""

from __future__ import annotations

from uuid import UUID

from legacyaas.domain.model.project import SourceProject
from legacyaas.domain.model.rules import RuleSet


class InMemoryProjectRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, SourceProject] = {}

    def save(self, project: SourceProject) -> None:
        self._by_id[project.id] = project

    def get(self, project_id: UUID) -> SourceProject | None:
        return self._by_id.get(project_id)

    def all(self) -> list[SourceProject]:
        return list(self._by_id.values())


class InMemoryRuleSetRepository:
    def __init__(self) -> None:
        self._by_project: dict[UUID, RuleSet] = {}

    def save(self, rule_set: RuleSet) -> None:
        self._by_project[rule_set.project_id] = rule_set

    def get_by_project(self, project_id: UUID) -> RuleSet | None:
        return self._by_project.get(project_id)

    def all(self) -> list[RuleSet]:
        return list(self._by_project.values())
