"""Renderizador composto (padrão Composite): agrega vários renderers num só port.

Permite ao pipeline gerar, de uma vez, Markdown + diagramas Mermaid + relatório
HTML, sem que o caso de uso saiba quantos renderers existem. Aberto para extensão
(basta passar mais um renderer), fechado para modificação — princípio O de SOLID.
"""

from __future__ import annotations

from legacyaas.domain.model.artifact import Artifact
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.rules import RuleSet
from legacyaas.domain.ports import ArtifactRenderer


class CompositeArtifactRenderer:
    def __init__(self, *renderers: ArtifactRenderer) -> None:
        self._renderers = renderers

    def render(self, rule_set: RuleSet, model: CanonicalModel) -> list[Artifact]:
        artifacts: list[Artifact] = []
        for renderer in self._renderers:
            artifacts.extend(renderer.render(rule_set, model))
        return artifacts
