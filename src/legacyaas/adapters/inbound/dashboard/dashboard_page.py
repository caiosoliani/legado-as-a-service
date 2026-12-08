"""Módulo C — monta o HTML do dashboard unificado (A + B) a partir do estado atual.

Presentation puro: lê os containers já existentes e renderiza. As ações
(aprovar/rejeitar regra, trocar estratégia, invocar) são feitas em JS vanilla
chamando os endpoints REST dos Módulos A e B. Nenhum domínio/aplicação novo.
"""

from __future__ import annotations

from html import escape

from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.config.container import Container
from legacyaas.domain.coexistence.models import Recommendation
from legacyaas.domain.model.artifact import ArtifactKind

_MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"

_REC_LABEL = {
    Recommendation.CUTOVER_SAFE: ("Seguro para cutover", "good"),
    Recommendation.HOLD: ("Segurar — há divergências", "bad"),
    Recommendation.INSUFFICIENT_DATA: ("Dados insuficientes", "muted"),
}

_STRATEGIES = [
    ("legacy_only", "Legado", 0),
    ("modern_only", "Moderno", 0),
    ("shadow", "Shadow", 0),
    ("canary", "Canary 50%", 50),
]


def render_dashboard(container: Container, coexistence: CoexistenceContainer) -> str:
    projects = container.projects.all()
    rule_sets = [rs for rs in (container.rule_sets.get_by_project(p.id) for p in projects) if rs]
    total_rules = sum(len(rs.rules) for rs in rule_sets)
    approved = sum(len(rs.approved) for rs in rule_sets)

    operations = coexistence.operations.all()
    cutover_ready = sum(
        1
        for op in operations
        if coexistence.get_parity.execute(op.id).recommendation is Recommendation.CUTOVER_SAFE
    )

    kpis = _kpis(len(projects), total_rules, approved, cutover_ready)
    projects_html = "".join(_project_section(container, p) for p in projects) or (
        "<p class='muted'>Nenhum projeto extraído ainda.</p>"
    )
    coexistence_html = "".join(_operation_card(coexistence, op) for op in operations) or (
        "<p class='muted'>Nenhuma operação de convivência registrada.</p>"
    )

    return (
        "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Legado as-a-Service — Painel</title>"
        f"<style>{_CSS}</style></head><body><div class='wrap'>"
        "<header><div class='eyebrow'>Legado as-a-Service · Painel unificado</div>"
        "<h1>Modernização assistida — visão de comando</h1>"
        "<p class='muted'>Do entendimento do legado (Módulo A) à convivência sem risco (Módulo B).</p>"
        "</header>"
        f"<section class='kpis'>{kpis}</section>"
        "<h2>🧠 Regras de negócio extraídas <span class='muted'>· Módulo A</span></h2>"
        f"{projects_html}"
        "<h2>🛡️ Convivência &amp; paridade <span class='muted'>· Módulo B (Strangler Fig)</span></h2>"
        f"{coexistence_html}"
        "<footer>PoC acadêmica · dados em memória · custo zero.</footer>"
        "</div>"
        f"<script src='{_MERMAID_CDN}'></script><script>{_JS}</script>"
        "</body></html>"
    )


def _kpis(projects: int, rules: int, approved: int, cutover_ready: int) -> str:
    cards = [
        (projects, "Projetos"),
        (rules, "Regras extraídas"),
        (approved, "Regras aprovadas"),
        (cutover_ready, "Operações prontas p/ cutover"),
    ]
    return "".join(f"<div class='kpi'><div class='n'>{n}</div><div class='l'>{escape(rotulo)}</div></div>" for n, rotulo in cards)


def _project_section(container: Container, project) -> str:
    rule_set = container.rule_sets.get_by_project(project.id)
    model = container.model_for(project.id)
    rules_html = (
        "".join(_rule_row(r) for r in rule_set.rules)
        if rule_set and rule_set.rules
        else "<p class='muted'>Sem regras.</p>"
    )
    diagrams_html = _diagrams(rule_set, model) if (rule_set and model) else ""
    return (
        "<div class='panel'>"
        f"<h3>{escape(project.name)} <span class='badge'>{escape(project.status.value)}</span></h3>"
        f"<div class='rules'>{rules_html}</div>"
        f"{diagrams_html}"
        "</div>"
    )


def _rule_row(rule) -> str:
    c = rule.citation
    return (
        "<div class='rule'>"
        "<div class='rule-main'>"
        f"<div class='stmt'>{escape(rule.statement)}</div>"
        f"<div class='cite'>{escape(rule.rule_type.value)} · <code>{escape(c.unit)}</code> "
        f"linhas {c.start_line}–{c.end_line} · confiança {rule.confidence:.0%}</div>"
        "</div>"
        "<div class='rule-actions'>"
        f"<span class='badge status-{escape(rule.status.value)}'>{escape(rule.status.value)}</span>"
        f"<button onclick=\"review('{rule.id}','approve')\">Aprovar</button>"
        f"<button class='ghost' onclick=\"review('{rule.id}','reject')\">Rejeitar</button>"
        "</div></div>"
    )


def _diagrams(rule_set, model) -> str:
    artifacts = {a.kind: a.content for a in MermaidRenderer().render(rule_set, model)}
    flow = escape(artifacts.get(ArtifactKind.FLOW_DIAGRAM, ""))
    deps = escape(artifacts.get(ArtifactKind.DEPENDENCY_DIAGRAM, ""))
    return (
        "<div class='diagrams'>"
        f"<div class='diagram'><div class='dlabel'>Fluxo</div><pre class='mermaid'>{flow}</pre></div>"
        f"<div class='diagram'><div class='dlabel'>Dependências</div><pre class='mermaid'>{deps}</pre></div>"
        "</div>"
    )


def _operation_card(coexistence: CoexistenceContainer, op) -> str:
    parity = coexistence.get_parity.execute(op.id)
    divergences = coexistence.ledger.divergences_for(op.id)
    rate = round(parity.parity_rate * 100)
    rec_label, rec_css = _REC_LABEL[parity.recommendation]
    current = op.strategy.kind.value

    strat_buttons = "".join(
        f"<button class='chip{' active' if kind == current else ''}' "
        f"onclick=\"setStrategy('{op.id}','{kind}',{pct})\">{escape(label)}</button>"
        for kind, label, pct in _STRATEGIES
    )
    refs = "".join(f"<li>{escape(r)}</li>" for r in op.rule_refs)
    div_items = (
        "".join(f"<li><code>{escape(d.detail)}</code></li>" for d in divergences)
        or "<li class='muted'>nenhuma divergência</li>"
    )

    return (
        "<div class='panel'>"
        f"<h3>{escape(op.id)} <span class='badge'>{escape(current)}</span></h3>"
        f"<p class='muted'>{escape(op.description)}</p>"
        f"<div class='refs'><strong>Regra do Módulo A:</strong><ul>{refs}</ul></div>"
        f"<div class='strats'>{strat_buttons}</div>"
        "<div class='parity'>"
        f"<div class='gauge'><div class='fill' style='width:{rate}%'></div></div>"
        f"<div class='gline'>Paridade <strong>{rate}%</strong> "
        f"({parity.total - parity.divergences}/{parity.total}) · "
        f"<span class='badge rec-{rec_css}'>{escape(rec_label)}</span></div>"
        "</div>"
        "<div class='invoke'>"
        f"<input id='base-{escape(op.id)}' type='number' value='100' step='0.01'> "
        f"<button onclick=\"invokeOp('{op.id}')\">Invocar (gera tráfego)</button>"
        "</div>"
        f"<details><summary>Divergências ({parity.divergences})</summary><ul>{div_items}</ul></details>"
        "</div>"
    )


_CSS = """
:root{--bg:#f6f8fc;--panel:#fff;--ink:#141a26;--muted:#57617a;--line:#e6eaf2;--accent:#2f6df6;--accent2:#7c3aed;--good:#12a150;--bad:#dc2626;}
@media (prefers-color-scheme:dark){:root{--bg:#0c111c;--panel:#141b2a;--ink:#e9edf6;--muted:#98a3ba;--line:#222c40;--accent:#5b8bff;--accent2:#a978ff;}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.55;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:1000px;margin:0 auto;padding:1.5rem 1.25rem 4rem}
header{padding:1rem 0 1.2rem;border-bottom:1px solid var(--line);margin-bottom:1.2rem}
.eyebrow{color:var(--accent);font-weight:700;letter-spacing:.1em;text-transform:uppercase;font-size:.72rem}
h1{font-size:1.7rem;margin:.3rem 0 .4rem}
h2{font-size:1.2rem;margin:2rem 0 .8rem}
h3{font-size:1.05rem;margin:0 0 .5rem;display:flex;gap:.5rem;align-items:center;flex-wrap:wrap}
.muted{color:var(--muted)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.8rem}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:1rem 1.1rem}
.kpi .n{font-size:2rem;font-weight:800;background:linear-gradient(90deg,var(--accent),var(--accent2));-webkit-background-clip:text;background-clip:text;color:transparent}
.kpi .l{font-size:.82rem;color:var(--muted)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:1.2rem;margin-bottom:1rem}
.rule{display:flex;justify-content:space-between;gap:1rem;padding:.7rem 0;border-bottom:1px solid var(--line);flex-wrap:wrap}
.rule:last-child{border-bottom:none}
.stmt{font-weight:600}
.cite{font-size:.8rem;color:var(--muted)}
.rule-actions{display:flex;gap:.4rem;align-items:center}
button{border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:8px;padding:.35rem .7rem;font-size:.82rem;font-weight:600;cursor:pointer}
button.ghost{background:transparent;color:var(--ink);border-color:var(--line)}
button.chip{background:transparent;color:var(--ink);border-color:var(--line);font-weight:600}
button.chip.active{background:var(--accent);color:#fff;border-color:var(--accent)}
.badge{border:1px solid var(--line);border-radius:999px;padding:.1rem .55rem;font-size:.72rem;font-weight:700}
.status-approved{color:var(--good)}.status-rejected{color:var(--bad)}.status-pending{color:var(--muted)}.status-edited{color:var(--accent)}
.rec-good{color:var(--good)}.rec-bad{color:var(--bad)}.rec-muted{color:var(--muted)}
code{font-family:ui-monospace,Consolas,monospace;font-size:.85em}
.diagrams{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin-top:1rem}
@media (max-width:640px){.diagrams{grid-template-columns:1fr}}
.diagram{border:1px solid var(--line);border-radius:12px;padding:.7rem;overflow-x:auto}
.dlabel{font-size:.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:.05em;margin-bottom:.3rem}
.strats{display:flex;gap:.4rem;flex-wrap:wrap;margin:.6rem 0}
.gauge{height:12px;background:var(--line);border-radius:999px;overflow:hidden;margin:.5rem 0 .3rem}
.gauge .fill{height:100%;background:linear-gradient(90deg,var(--good),var(--accent))}
.gline{font-size:.85rem}
.invoke{margin:.7rem 0}
.invoke input{padding:.35rem .5rem;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);width:120px}
.refs ul,details ul{margin:.3rem 0;padding-left:1.2rem;font-size:.85rem}
footer{margin-top:2rem;padding-top:1rem;border-top:1px solid var(--line);color:var(--muted);font-size:.8rem}
"""

_JS = """
async function review(id, action){
  await fetch('/api/v1/rules/'+id+'/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:action})});
  location.reload();
}
async function setStrategy(id, kind, percent){
  await fetch('/api/v1/operations/'+id+'/strategy',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:kind, canary_percent: percent||0})});
  location.reload();
}
async function invokeOp(id){
  var el = document.getElementById('base-'+id);
  var base = el ? Number(el.value || 100) : 100;
  await fetch('/api/v1/operations/'+id+'/invoke',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({base:base})});
  location.reload();
}
if (window.mermaid){
  var dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  mermaid.initialize({ startOnLoad:true, theme: dark ? 'dark' : 'default' });
}
"""
