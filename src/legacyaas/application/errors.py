"""Erros da camada de aplicação."""

from __future__ import annotations


class ApplicationError(Exception):
    """Base para erros de caso de uso."""


class ProjectNotFound(ApplicationError):
    def __init__(self, project_id) -> None:
        super().__init__(f"projeto não encontrado: {project_id}")
        self.project_id = project_id


class UnsupportedLanguage(ApplicationError):
    def __init__(self, project_name: str) -> None:
        super().__init__(
            f"nenhum adaptador de linguagem suporta o projeto '{project_name}'"
        )


class OperationNotFound(ApplicationError):
    def __init__(self, operation_id: str) -> None:
        super().__init__(f"operação de convivência não encontrada: {operation_id}")
        self.operation_id = operation_id
