"""Testes do renderizador composto — combina múltiplos renderers no mesmo port."""

from uuid import uuid4

from legacyaas.adapters.outbound.rendering.composite_renderer import CompositeArtifactRenderer
from legacyaas.adapters.outbound.rendering.html_renderer import HtmlArtifactRenderer
from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.domain.model.artifact import ArtifactKind
from legacyaas.domain.model.ir import CanonicalModel, SourceUnit
from legacyaas.domain.model.rules import RuleSet
from legacyaas.domain.ports import ArtifactRenderer


def _fixtures():
    pid = uuid4()
    model = CanonicalModel(project_id=pid, units=(SourceUnit("A.cbl", "cobol", 3),))
    return RuleSet(project_id=pid), model


def test_satisfies_port() -> None:
    renderer = CompositeArtifactRenderer(MermaidRenderer(), HtmlArtifactRenderer())
    assert isinstance(renderer, ArtifactRenderer)


def test_combines_all_renderers() -> None:
    renderer = CompositeArtifactRenderer(MermaidRenderer(), HtmlArtifactRenderer())
    rule_set, model = _fixtures()
    artifacts = renderer.render(rule_set, model)
    kinds = {a.kind for a in artifacts}
    assert ArtifactKind.FUNCTIONAL_DOC in kinds
    assert ArtifactKind.FLOW_DIAGRAM in kinds
    assert ArtifactKind.DEPENDENCY_DIAGRAM in kinds
    assert ArtifactKind.HTML_REPORT in kinds
    assert len(artifacts) == 4
