"""Agregado raiz do projeto de extração (RF1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID, uuid4


class ProjectStatus(str, Enum):
    CREATED = "created"
    PARSING = "parsing"
    EXTRACTING = "extracting"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class SourceFile:
    """Um arquivo de fonte legada submetido pelo usuário."""

    name: str
    content: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("SourceFile.name não pode ser vazio")


@dataclass
class SourceProject:
    """Pacote de fontes legadas submetido para extração."""

    name: str
    files: list[SourceFile]
    language_hint: str | None = None
    status: ProjectStatus = ProjectStatus.CREATED
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not self.files:
            raise ValueError("um projeto precisa de ao menos um arquivo")

    def transition_to(self, status: ProjectStatus) -> None:
        self.status = status

    def sources(self) -> dict[str, str]:
        """Mapa {nome_do_arquivo: conteúdo} para os adaptadores."""
        return {f.name: f.content for f in self.files}
