"""Testes do renderizador HTML (RF5) — relatório visual para executivos."""

from uuid import uuid4

from legacyaas.adapters.outbound.rendering.html_renderer import HtmlArtifactRenderer
from legacyaas.domain.model.artifact import ArtifactFormat, ArtifactKind
from legacyaas.domain.model.ir import (
    CanonicalModel,
    ControlFlowNode,
    Dependency,
    SourceCitation,
    SourceUnit,
)
from legacyaas.domain.model.rules import BusinessRuleCandidate, RuleSet, RuleType


def _model(pid) -> CanonicalModel:
    return CanonicalModel(
        project_id=pid,
        units=(SourceUnit("PGM01.cbl", "cobol", 120),),
        control_flow=(ControlFlowNode("MAIN", "MAIN-PARA", "unit"),),
        dependencies=(Dependency("MAIN", "CALC", "perform"),),
    )


def _rule_set(pid) -> RuleSet:
    rs = RuleSet(project_id=pid)
    rs.add_candidate(
        BusinessRuleCandidate(
            "Saldo não pode ser negativo",
            RuleType.VALIDATION,
            SourceCitation("PGM01.cbl", 10, 15),
            confidence=0.9,
        )
    )
    return rs


def _render():
    pid = uuid4()
    return HtmlArtifactRenderer().render(_rule_set(pid), _model(pid))


def test_produces_single_html_artifact() -> None:
    artifacts = _render()
    assert len(artifacts) == 1
    assert artifacts[0].kind is ArtifactKind.HTML_REPORT
    assert artifacts[0].fmt is ArtifactFormat.HTML


def test_html_is_a_full_document() -> None:
    content = _render()[0].content.lower()
    assert "<!doctype html>" in content
    assert "<html" in content and "</html>" in content


def test_html_contains_rule_and_citation() -> None:
    content = _render()[0].content
    assert "Saldo não pode ser negativo" in content
    assert "PGM01.cbl" in content


def test_html_embeds_mermaid_diagrams() -> None:
    content = _render()[0].content
    assert 'class="mermaid"' in content
    assert "flowchart TD" in content  # diagrama de fluxo embutido


def test_html_escapes_dangerous_content() -> None:
    pid = uuid4()
    rs = RuleSet(project_id=pid)
    rs.add_candidate(
        BusinessRuleCandidate(
            "regra com <script>alert(1)</script>",
            RuleType.DECISION,
            SourceCitation("X.cbl", 1, 1),
            confidence=0.5,
        )
    )
    content = HtmlArtifactRenderer().render(rs, _model(pid))[0].content
    assert "<script>alert(1)</script>" not in content
    assert "&lt;script&gt;" in content
