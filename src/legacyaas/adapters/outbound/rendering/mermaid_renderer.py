"""Renderizador de artefatos (RF5): documentação funcional viva + diagramas Mermaid.

Trabalha apenas sobre a IR canônica e o RuleSet — não conhece COBOL. Por isso o
mesmo renderizador serve a qualquer linguagem legada suportada no futuro.
"""

from __future__ import annotations

import re

from legacyaas.domain.model.artifact import Artifact, ArtifactFormat, ArtifactKind
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.rules import RuleSet, RuleType

_TYPE_TITLES = {
    RuleType.VALIDATION: "Validações",
    RuleType.CALCULATION: "Cálculos",
    RuleType.DECISION: "Decisões",
    RuleType.FLOW: "Fluxos",
}


def _node_id(raw: str) -> str:
    """Sanitiza um identificador para uso seguro em Mermaid."""
    return re.sub(r"[^0-9A-Za-z_]", "_", raw) or "n"


class MermaidRenderer:
    def render(self, rule_set: RuleSet, model: CanonicalModel) -> list[Artifact]:
        return [
            Artifact(
                kind=ArtifactKind.FUNCTIONAL_DOC,
                fmt=ArtifactFormat.MARKDOWN,
                filename="regras-de-negocio.md",
                content=self._functional_doc(rule_set),
            ),
            Artifact(
                kind=ArtifactKind.FLOW_DIAGRAM,
                fmt=ArtifactFormat.MERMAID,
                filename="fluxo.mmd",
                content=self._flow_diagram(model),
            ),
            Artifact(
                kind=ArtifactKind.DEPENDENCY_DIAGRAM,
                fmt=ArtifactFormat.MERMAID,
                filename="dependencias.mmd",
                content=self._dependency_diagram(model),
            ),
        ]

    # ---- documentação funcional -------------------------------------------
    def _functional_doc(self, rule_set: RuleSet) -> str:
        total = len(rule_set.rules)
        lines = [
            "# Documentação Funcional — Regras de Negócio",
            "",
            f"_{total} regra(s) extraída(s): "
            f"{len(rule_set.approved)} aprovada(s), {len(rule_set.pending)} pendente(s)._",
            "",
        ]
        for rule_type in RuleType:
            group = [r for r in rule_set.rules if r.rule_type is rule_type]
            if not group:
                continue
            lines.append(f"## {_TYPE_TITLES[rule_type]}")
            lines.append("")
            for rule in group:
                c = rule.citation
                lines.append(
                    f"- **{rule.statement}** "
                    f"_(confiança {rule.confidence:.2f}, status: {rule.status.value})_"
                )
                lines.append(
                    f"  - Origem: `{c.unit}` linhas {c.start_line}–{c.end_line}"
                )
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    # ---- diagrama de fluxo -------------------------------------------------
    def _flow_diagram(self, model: CanonicalModel) -> str:
        lines = ["flowchart TD"]
        nodes = model.control_flow or tuple(
            # fallback: sem fluxo detalhado, mostra as unidades como nós
            type("Node", (), {"id": u.name, "label": u.name})()
            for u in model.units
        )
        for node in nodes:
            lines.append(f'    {_node_id(node.id)}["{node.label}"]')
        for dep in model.dependencies:
            if dep.kind in ("perform", "call"):
                lines.append(
                    f"    {_node_id(dep.source)} -->|{dep.kind}| {_node_id(dep.target)}"
                )
        return "\n".join(lines) + "\n"

    # ---- diagrama de dependências -----------------------------------------
    def _dependency_diagram(self, model: CanonicalModel) -> str:
        lines = ["graph LR"]
        if model.dependencies:
            for dep in model.dependencies:
                lines.append(
                    f"    {_node_id(dep.source)} -->|{dep.kind}| {_node_id(dep.target)}"
                )
        else:
            for unit in model.units:
                lines.append(f'    {_node_id(unit.name)}["{unit.name}"]')
        return "\n".join(lines) + "\n"
