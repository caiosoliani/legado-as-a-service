"""Testes do renderizador de artefatos (RF5): doc viva + diagramas Mermaid."""

from uuid import uuid4

from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.domain.model.artifact import ArtifactFormat, ArtifactKind
from legacyaas.domain.model.ir import (
    CanonicalModel,
    ControlFlowNode,
    Dependency,
    SourceUnit,
)
from legacyaas.domain.model.ir import SourceCitation
from legacyaas.domain.model.rules import BusinessRuleCandidate, RuleSet, RuleType


def _model(project_id) -> CanonicalModel:
    return CanonicalModel(
        project_id=project_id,
        units=(SourceUnit("PGM01.cbl", "cobol", 120),),
        control_flow=(
            ControlFlowNode("MAIN", "MAIN-PARA", "unit"),
            ControlFlowNode("CALC", "CALC-TARIFA", "unit"),
        ),
        dependencies=(Dependency("MAIN", "CALC", "perform"),),
    )


def _rule_set(project_id) -> RuleSet:
    rs = RuleSet(project_id=project_id)
    rs.add_candidate(
        BusinessRuleCandidate(
            "Saldo não pode ser negativo",
            RuleType.VALIDATION,
            SourceCitation("PGM01.cbl", 10, 15),
            confidence=0.9,
        )
    )
    return rs


def test_renders_three_artifacts() -> None:
    pid = uuid4()
    artifacts = MermaidRenderer().render(_rule_set(pid), _model(pid))
    assert len(artifacts) == 3


def test_functional_doc_has_rule_and_citation() -> None:
    pid = uuid4()
    artifacts = MermaidRenderer().render(_rule_set(pid), _model(pid))
    doc = next(a for a in artifacts if a.kind is ArtifactKind.FUNCTIONAL_DOC)
    assert doc.fmt is ArtifactFormat.MARKDOWN
    assert "Saldo não pode ser negativo" in doc.content
    assert "PGM01.cbl" in doc.content
    assert "10" in doc.content and "15" in doc.content


def test_flow_diagram_is_mermaid_with_edge() -> None:
    pid = uuid4()
    artifacts = MermaidRenderer().render(_rule_set(pid), _model(pid))
    flow = next(a for a in artifacts if a.kind is ArtifactKind.FLOW_DIAGRAM)
    assert flow.fmt is ArtifactFormat.MERMAID
    assert "flowchart TD" in flow.content
    assert "MAIN" in flow.content and "CALC" in flow.content
    assert "-->" in flow.content


def test_dependency_diagram_is_mermaid() -> None:
    pid = uuid4()
    artifacts = MermaidRenderer().render(_rule_set(pid), _model(pid))
    dep = next(a for a in artifacts if a.kind is ArtifactKind.DEPENDENCY_DIAGRAM)
    assert "graph LR" in dep.content
