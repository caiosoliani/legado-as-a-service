"""Gera prototipo/referencia/scionforge-croqui-v1.1.html a partir do croqui, só com as correções da seção 6 da spec da Fase 1.

Uso: python scripts/gerar_referencia_v11.py .
"""

import pathlib
import sys

raiz = pathlib.Path(sys.argv[1])
src = (raiz / "prototipo" / "scionforge-croqui.html").read_text(encoding="utf-8")


def troca(antigo: str, novo: str, vezes: int = 1) -> None:
    global src
    n = src.count(antigo)
    if n != vezes:
        raise SystemExit(f"esperava {vezes}x, achei {n}x: {antigo[:80]!r}")
    src = src.replace(antigo, novo)


# Cabeçalho: identifica a referência sem mudar nada visível.
troca("<!DOCTYPE html>\n", "<!DOCTYPE html>\n<!-- Referência v1.1 da Fase 1: croqui + correções da seção 6 de planejamento/fase-1-casca-fiel.md. Congelada: mudar só com aprovação. -->\n")

# Correção 3: 2.031 -> 2.057 arquivos.
troca("2.031", "2.057", 2)

# Correção 4: risco do Cheque Especial no roadmap = 5.
troca("<b>Cheque Especial</b>${risk(4)}", "<b>Cheque Especial</b>${risk(5)}")

# Correção 1: camada 4.
# 1a. Estilo do novo status "decisão de negócio pendente".
troca(".status.dead{", ".status.biz{background:var(--danger-soft);color:var(--danger)}\n.status.dead{")
# 1b. Regras em conflito começam como decisão de negócio, fora de qualquer aprovação.
troca("rules:Object.fromEntries(RULES.map(r=>[r.id, r.dead?'dead':'pend']))",
      "rules:Object.fromEntries(RULES.map(r=>[r.id, r.dead?'dead':r.conflict?'biz':'pend']))")
troca("dead:['dead','Inativa']};", "dead:['dead','Inativa'],biz:['biz','Decisão de negócio pendente']};")
# 1c. Regras abaixo de 0,90 sem decisão bloqueiam o gate.
troca("const ruleById = id => RULES.find(r=>r.id===id);",
      "const ruleById = id => RULES.find(r=>r.id===id);\n"
      "const lowPending = () => RULES.filter(r=>r.conf<.9 && S.rules[r.id]==='pend').sort((a,b)=>a.conf-b.conf);")
troca("const blocked = n===4 && !S.edits['RN-207'];",
      "const low = n===4 ? lowPending() : [], blocked = low.length>0;")
troca("${n===4?`<button class=\"btn\" data-edit=\"RN-207\">Revisar RN-207</button>`",
      "${n===4?(blocked?`<button class=\"btn\" data-edit=\"${low[0].id}\">Revisar ${low[0].id}</button>`:'')")
troca("${blocked?`<div class=\"note\" style=\"color:var(--warn)\">Revise a RN-207 (confiança 0,62) antes de aprovar. Aprovação em lote só vale para confiança alta.</div>`:''}",
      "${blocked?`<div class=\"note\" style=\"color:var(--warn)\">${low.length===1?`Falta decidir a ${low[0].id}`:`Faltam ${low.length} regras com confiança abaixo de 0,90 (${low.map(r=>r.id).join(', ')})`}. Aprove ou corrija cada uma na tabela antes de aprovar a camada. Aprovação em lote só vale para confiança alta.</div>`:''}")
troca("'1 regra de confiança baixa (RN-207)'", "'5 regras abaixo de 0,90 pedem decisão individual'")
troca("if(n===4 && !S.edits['RN-207']){ toast('Revise a RN-207 antes de aprovar esta camada.'); return; }",
      "if(n===4 && lowPending().length){ toast('Decida cada regra com confiança abaixo de 0,90 antes de aprovar esta camada.'); return; }")
# Ao aprovar a camada, só as pendentes de confiança alta são aprovadas; o par em conflito continua como decisão de negócio.
troca("if(n===4){ RULES.forEach(r=>{ if(S.rules[r.id]==='pend') S.rules[r.id]='ok'; });",
      "if(n===4){ RULES.forEach(r=>{ if(S.rules[r.id]==='pend' && r.conf>=.9) S.rules[r.id]='ok'; });")
# Depois de decidir uma regra, o gate se atualiza.
troca("renderPhase(4,{}); renderKpis(); S.audit.push({who:'Ana Ribeiro',when:hhmm(S.clock),what:`Aprovou ${d.approve}`,hash:Math.random().toString(16).slice(2,8)}); renderBottom(); return; }",
      "renderPhase(4,{}); renderKpis(); S.audit.push({who:'Ana Ribeiro',when:hhmm(S.clock),what:`Aprovou ${d.approve}`,hash:Math.random().toString(16).slice(2,8)}); renderBottom(); if(S.live===4 && !S.approved[4]) showGate(4); return; }")

# Correção 2: só o ajuste principal está roteirizado; os outros recebem resposta honesta.
troca("async function applyAdjust(n, text){\n",
      "const ADJ_MAIN = {1:/tribut/i, 2:/cpmf/i, 3:/tarif/i};\n"
      "const ADJ_OK = {1:/separ|divid/i, 2:/mort/i, 3:/don[oa]/i};\n"
      "async function applyAdjust(n, text){\n"
      "  if(!(ADJ_MAIN[n]&&ADJ_MAIN[n].test(text)&&ADJ_OK[n].test(text))){\n"
      "    push(esc(text), 'user');\n"
      "    push(`<p>No modo demonstração, só o ajuste principal desta camada está roteirizado (<b>${esc(GATE[n].adj[GATE[n].adjMain])}</b>). Este pedido chega com o motor de análise, na Fase 3. Nada mudou na camada.</p>`);\n"
      "    S.gateMode='wait'; showGate(n); return;\n"
      "  }\n")

destino = raiz / "prototipo" / "referencia" / "scionforge-croqui-v1.1.html"
destino.parent.mkdir(exist_ok=True)
destino.write_text(src, encoding="utf-8", newline="\n")
print("ok", destino)
