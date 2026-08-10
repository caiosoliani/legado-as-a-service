"""DTOs da API (pydantic) — traduzem entre o domínio e o JSON HTTP.

Mantêm o domínio livre de pydantic: a conversão vive só nesta borda (inbound).
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from legacyaas.domain.model.artifact import Artifact
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.project import SourceProject
from legacyaas.domain.model.rules import BusinessRule


class ProjectDTO(BaseModel):
    id: UUID
    name: str
    status: str
    files: list[str]

    @classmethod
    def from_domain(cls, project: SourceProject) -> "ProjectDTO":
        return cls(
            id=project.id,
            name=project.name,
            status=project.status.value,
            files=[f.name for f in project.files],
        )


class ExtractSummaryDTO(BaseModel):
    project_id: UUID
    status: str
    rules: int
    artifacts: list[str]


class CitationDTO(BaseModel):
    unit: str
    start_line: int
    end_line: int


class RuleDTO(BaseModel):
    id: UUID
    statement: str
    type: str
    conditions: list[str]
    actions: list[str]
    citation: CitationDTO
    confidence: float
    status: str

    @classmethod
    def from_domain(cls, rule: BusinessRule) -> "RuleDTO":
        return cls(
            id=rule.id,
            statement=rule.statement,
            type=rule.rule_type.value,
            conditions=list(rule.conditions),
            actions=list(rule.actions),
            citation=CitationDTO(
                unit=rule.citation.unit,
                start_line=rule.citation.start_line,
                end_line=rule.citation.end_line,
            ),
            confidence=rule.confidence,
            status=rule.status.value,
        )


class ReviewRequestDTO(BaseModel):
    action: Literal["approve", "reject", "edit"]
    statement: str | None = None


class ArtifactDTO(BaseModel):
    id: UUID
    kind: str
    format: str
    filename: str

    @classmethod
    def from_domain(cls, artifact: Artifact) -> "ArtifactDTO":
        return cls(
            id=artifact.id,
            kind=artifact.kind.value,
            format=artifact.fmt.value,
            filename=artifact.filename,
        )


class DataElementDTO(BaseModel):
    name: str
    canonical_type: str
    length: int | None


class UnitDTO(BaseModel):
    name: str
    language: str
    line_count: int


class NodeDTO(BaseModel):
    id: str
    label: str
    kind: str


class DependencyDTO(BaseModel):
    source: str
    target: str
    kind: str


class ModelDTO(BaseModel):
    project_id: UUID
    units: list[UnitDTO]
    data_elements: list[DataElementDTO]
    control_flow: list[NodeDTO]
    dependencies: list[DependencyDTO]

    @classmethod
    def from_domain(cls, model: CanonicalModel) -> "ModelDTO":
        return cls(
            project_id=model.project_id,
            units=[UnitDTO(name=u.name, language=u.language, line_count=u.line_count) for u in model.units],
            data_elements=[
                DataElementDTO(name=d.name, canonical_type=d.canonical_type, length=d.length)
                for d in model.data_elements
            ],
            control_flow=[NodeDTO(id=n.id, label=n.label, kind=n.kind) for n in model.control_flow],
            dependencies=[
                DependencyDTO(source=e.source, target=e.target, kind=e.kind) for e in model.dependencies
            ],
        )
