"""Renderizador HTML (RF5): relatório visual auto-contido para times de produto/executivos.

Gera um documento HTML único, com CSS embutido (tema claro/escuro), badges de
status/confiança e os diagramas Mermaid renderizados no navegador. Reaproveita o
`MermaidRenderer` para os diagramas — não duplica a lógica de grafo.

Mermaid é carregado via CDN para renderizar os diagramas ao abrir no navegador
(ex.: GitHub Pages). O restante do relatório é 100% offline.
"""

from __future__ import annotations

from html import escape

from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.domain.model.artifact import Artifact, ArtifactFormat, ArtifactKind
from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.rules import BusinessRule, RuleSet, RuleType

_TYPE_TITLES = {
    RuleType.VALIDATION: "Validações",
    RuleType.CALCULATION: "Cálculos",
    RuleType.DECISION: "Decisões",
    RuleType.FLOW: "Fluxos",
}
_MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"


def _confidence_label(value: float) -> tuple[str, str]:
    if value >= 0.75:
        return "alta", "high"
    if value >= 0.5:
        return "média", "med"
    return "baixa", "low"


class HtmlArtifactRenderer:
    def __init__(self) -> None:
        self._mermaid = MermaidRenderer()

    def render(self, rule_set: RuleSet, model: CanonicalModel) -> list[Artifact]:
        diagrams = {a.kind: a.content for a in self._mermaid.render(rule_set, model)}
        html = self._build(
            rule_set,
            model,
            flow=diagrams[ArtifactKind.FLOW_DIAGRAM],
            deps=diagrams[ArtifactKind.DEPENDENCY_DIAGRAM],
        )
        return [
            Artifact(
                kind=ArtifactKind.HTML_REPORT,
                fmt=ArtifactFormat.HTML,
                filename="relatorio.html",
                content=html,
            )
        ]

    def _build(self, rule_set: RuleSet, model: CanonicalModel, flow: str, deps: str) -> str:
        total = len(rule_set.rules)
        approved = len(rule_set.approved)
        pending = len(rule_set.pending)
        by_type = {rt: [r for r in rule_set.rules if r.rule_type is rt] for rt in RuleType}

        rule_sections = "".join(
            self._rule_section(rt, rules) for rt, rules in by_type.items() if rules
        )
        data_rows = "".join(
            f"<tr><td><code>{escape(d.name)}</code></td><td>{escape(d.canonical_type)}</td>"
            f"<td>{d.length if d.length is not None else '—'}</td></tr>"
            for d in model.data_elements
        )
        data_table = (
            f"<table class='data'><thead><tr><th>Campo</th><th>Tipo</th><th>Tamanho</th></tr></thead>"
            f"<tbody>{data_rows}</tbody></table>"
            if data_rows
            else "<p class='muted'>Nenhum item de dado extraído.</p>"
        )

        return _TEMPLATE.format(
            total=total,
            approved=approved,
            pending=pending,
            units=len(model.units),
            rule_sections=rule_sections,
            data_table=data_table,
            flow=escape(flow),
            deps=escape(deps),
            mermaid_cdn=_MERMAID_CDN,
        )

    def _rule_section(self, rule_type: RuleType, rules: list[BusinessRule]) -> str:
        cards = "".join(self._rule_card(r) for r in rules)
        return f"<h3>{escape(_TYPE_TITLES[rule_type])} <span class='count'>{len(rules)}</span></h3><div class='cards'>{cards}</div>"

    def _rule_card(self, rule: BusinessRule) -> str:
        c = rule.citation
        label, css = _confidence_label(rule.confidence)
        return (
            "<article class='card'>"
            f"<p class='statement'>{escape(rule.statement)}</p>"
            "<div class='meta'>"
            f"<span class='badge conf-{css}'>confiança {label} ({rule.confidence:.0%})</span>"
            f"<span class='badge status-{escape(rule.status.value)}'>{escape(rule.status.value)}</span>"
            f"<span class='cite'>📄 <code>{escape(c.unit)}</code> · linhas {c.start_line}–{c.end_line}</span>"
            "</div></article>"
        )


_TEMPLATE = """\
<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relatório de Regras de Negócio — Legado as-a-Service</title>
<style>
:root {{
  --bg:#f7f8fa; --panel:#ffffff; --ink:#1a1f2b; --muted:#5b6472; --line:#e5e8ee;
  --accent:#2f6df6; --high:#16a34a; --med:#d97706; --low:#dc2626;
}}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#0f1420; --panel:#161d2c; --ink:#e8ecf3; --muted:#9aa5b6; --line:#26304257;
           --accent:#5b8bff; }}
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  line-height:1.5; }}
.wrap {{ max-width:960px; margin:0 auto; padding:2rem 1.25rem 4rem; }}
header.hero {{ padding:1.5rem 0 1rem; border-bottom:1px solid var(--line); margin-bottom:1.5rem; }}
.eyebrow {{ color:var(--accent); font-weight:700; letter-spacing:.08em; text-transform:uppercase; font-size:.72rem; }}
h1 {{ font-size:1.7rem; margin:.3rem 0 .5rem; }}
.muted {{ color:var(--muted); }}
.stats {{ display:flex; flex-wrap:wrap; gap:.75rem; margin:1.25rem 0; }}
.stat {{ background:var(--panel); border:1px solid var(--line); border-radius:12px;
  padding:.85rem 1.1rem; min-width:120px; flex:1; }}
.stat .n {{ font-size:1.6rem; font-weight:700; }}
.stat .l {{ font-size:.78rem; color:var(--muted); }}
h2 {{ font-size:1.25rem; margin:2rem 0 .75rem; }}
h3 {{ font-size:1rem; margin:1.5rem 0 .6rem; display:flex; align-items:center; gap:.5rem; }}
.count {{ background:var(--line); color:var(--muted); border-radius:999px; padding:.05rem .55rem;
  font-size:.75rem; font-weight:600; }}
.cards {{ display:grid; gap:.6rem; }}
.card {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:.9rem 1rem; }}
.statement {{ margin:0 0 .55rem; font-weight:600; }}
.meta {{ display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; font-size:.8rem; }}
.badge {{ border-radius:999px; padding:.12rem .6rem; font-weight:600; font-size:.72rem;
  border:1px solid var(--line); }}
.conf-high {{ color:var(--high); }} .conf-med {{ color:var(--med); }} .conf-low {{ color:var(--low); }}
.status-pending {{ color:var(--muted); }} .status-approved {{ color:var(--high); }}
.status-rejected {{ color:var(--low); }} .status-edited {{ color:var(--accent); }}
.cite {{ color:var(--muted); }}
code {{ font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace; font-size:.85em; }}
table.data {{ width:100%; border-collapse:collapse; background:var(--panel);
  border:1px solid var(--line); border-radius:12px; overflow:hidden; }}
table.data th, table.data td {{ text-align:left; padding:.55rem .8rem; border-bottom:1px solid var(--line); }}
table.data th {{ font-size:.75rem; color:var(--muted); text-transform:uppercase; letter-spacing:.04em; }}
.diagram {{ background:var(--panel); border:1px solid var(--line); border-radius:12px;
  padding:1rem; overflow-x:auto; }}
footer {{ margin-top:2.5rem; padding-top:1rem; border-top:1px solid var(--line);
  color:var(--muted); font-size:.8rem; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">Legado as-a-Service · Módulo A</div>
    <h1>Relatório de Regras de Negócio</h1>
    <p class="muted">Documentação viva extraída automaticamente do sistema legado, com rastreabilidade à origem. Cada regra está pendente de validação por um especialista.</p>
  </header>

  <section class="stats">
    <div class="stat"><div class="n">{total}</div><div class="l">Regras extraídas</div></div>
    <div class="stat"><div class="n">{approved}</div><div class="l">Aprovadas</div></div>
    <div class="stat"><div class="n">{pending}</div><div class="l">Pendentes</div></div>
    <div class="stat"><div class="n">{units}</div><div class="l">Unidades de código</div></div>
  </section>

  <h2>Regras de negócio</h2>
  {rule_sections}

  <h2>Dados do sistema</h2>
  {data_table}

  <h2>Fluxo do programa</h2>
  <div class="diagram"><pre class="mermaid">{flow}</pre></div>

  <h2>Dependências</h2>
  <div class="diagram"><pre class="mermaid">{deps}</pre></div>

  <footer>
    Gerado pelo motor de extração do <strong>Legado as-a-Service</strong> ·
    regras sinalizadas como pendentes exigem validação humana antes de uso.
  </footer>
</div>
<script src="{mermaid_cdn}"></script>
<script>
  if (window.mermaid) {{
    const dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    mermaid.initialize({{ startOnLoad: true, theme: dark ? 'dark' : 'default' }});
  }}
</script>
</body>
</html>
"""
