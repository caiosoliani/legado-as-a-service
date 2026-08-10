"""Artefatos gerados a partir de um RuleSet (RF5): doc viva + diagramas."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID, uuid4


class ArtifactKind(str, Enum):
    FUNCTIONAL_DOC = "functional_doc"
    FLOW_DIAGRAM = "flow_diagram"
    DEPENDENCY_DIAGRAM = "dependency_diagram"
    HTML_REPORT = "html_report"


class ArtifactFormat(str, Enum):
    MARKDOWN = "markdown"
    HTML = "html"
    MERMAID = "mermaid"


@dataclass(frozen=True)
class Artifact:
    kind: ArtifactKind
    fmt: ArtifactFormat
    filename: str
    content: str
    id: UUID = field(default_factory=uuid4)
