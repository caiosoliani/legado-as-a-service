/* O canvas de cada camada: ferramentas do topo, mapa ou tabela, e o resumo final.
   Movido do croqui; o que era constante do exemplo agora vem do conteúdo da versão. */

import { ic, esc, $, fmt, negrito } from './util.js';
import { S, PH } from './estado.js';
import { D, conteudo } from './dados.js';
import { MAP } from './mapa.js';
import { paneEl } from './paineis.js';

export function toolsBar(n, extra){
  const p=PH[n];
  const ver = S.ver[n];
  const verUi = ver===2 ? `<div class="seg" role="group" aria-label="Versão"><button data-ver="${n}:1" class="${S.diff[n]==='v1'?'on':''}">v1</button><button data-ver="${n}:2" class="${S.diff[n]!=='v1'?'on':''}">v2</button></div><button class="btn sm ${S.diff[n]==='diff'?'pri':''}" data-diff="${n}">${ic('diff')} Diferenças</button>` : '';
  const ro = S.approved[n] ? `<span class="pill good">${ic('check')} Aprovada</span>` : `<span class="pill ${S.running&&S.live===n?'acc':'demo'}">${S.running&&S.live===n?'Analisando…':'Pendente'}</span>`;
  return `<div class="canvas-tools"><h2>${esc(p.q)}</h2><span class="sp"></span>${extra||''}${verUi}${ro}</div>`;
}
const modeBtns = (n,alt) => `<div class="seg" role="group" aria-label="Forma de ver">${[['map','Mapa'],['tab',alt]].map(([m,l])=>`<button data-mode="${n}:${m}" class="${(S.mode[n]||'map')===m?'on':''}">${l}</button>`).join('')}</div>`;
export const isMap = n => n===1||n===2||((n===3||n===4)&&(S.mode[n]||'map')==='map');

/* Pílulas de diferença entre v1 e v2, calculadas pelo id das entidades (spec, seção 4.2). */
function pilulas(n){
  const a=conteudo(n,1), b=conteudo(n,2); if(!a||!b) return '';
  if(n===1){
    const ids=c=>c.capacidades.map(k=>k.id), va=ids(a), vb=ids(b);
    return vb.filter(i=>!va.includes(i)).reverse().map(i=>`<span class="pill good">+ ${esc((k=>k.rotulo_curto||k.nome)(b.capacidades.find(k=>k.id===i)))}</span>`).join('')
      + va.filter(i=>!vb.includes(i)).map(i=>`<span class="pill danger">− ${esc(a.capacidades.find(k=>k.id===i).nome)}</span>`).join('');
  }
  if(n===2) return b.componentes.filter(k=>k.morto&&!(a.componentes.find(x=>x.id===k.id)||{}).morto)
    .map(k=>`<span class="pill mute">${esc(k.id)} riscado: código morto</span>`).join('');
  return '';
}
export function mapPane(el, n, o){
  const alt = n===3?modeBtns(3,'Tabelas'):n===4?modeBtns(4,'Lista'):'';
  const df = S.diff[n]!=='diff'?'':pilulas(n);
  el.innerHTML = toolsBar(n, df+alt) + '<div class="mapslot"></div>';
  MAP.mount($('.mapslot',el), o);
}
export function renderPhase(n, opts){
  opts=opts||{};
  if(!conteudo(n)) return;
  const el = paneEl('phase:'+n);
  el.classList.toggle('mp', isMap(n));
  if(isMap(n)){ el.classList.remove('zoomin'); mapPane(el, n, {fresh:n===1&&opts.animate, to:opts.zoom||opts.animate?D.STORY[n]:null}); return; }
  if(opts.zoom){ el.classList.remove('zoomin'); void el.offsetWidth; el.classList.add('zoomin'); }
  ({0:r0,3:r3,4:r4,5:r5})[n](el, opts);
}

const SITUACAO = {suportado:['ok','Suportado'], so_estrutura:['rev','Só estrutura'], ignorado:['pend','Ignorado']};
const num = v => v==null?'—':fmt(v);

function r0(el){
  const c = conteudo(0), maior = Math.max(...c.quantidades.map(q=>q.valor)), r=c.redacao, ex=r.exemplo;
  el.innerHTML = toolsBar(0) + `<div class="inv">
   <div class="qty">${c.quantidades.map(q=>`<div class="pr"><span>${esc(q.nome)}</span><i style="--pc:var(--d-${q.cor});width:${q.valor/maior*100}%"></i><b class="num" style="font-size:18px">${q.valor}</b></div>`).join('')}</div>
   <div class="two">
    <div class="box"><h3>${ic('cap')} Adaptadores detectados</h3><table class="t">
      <tr><th>Adaptador</th><th class="num">Arquivos</th><th class="num">Linhas</th><th>Situação</th></tr>
      ${c.adaptadores.map(a=>`<tr><td>${esc(a.nome)}</td><td class="num">${num(a.arquivos)}</td><td class="num">${num(a.linhas)}</td><td><span class="status ${SITUACAO[a.situacao][0]}">${SITUACAO[a.situacao][1]}</span></td></tr>`).join('\n      ')}
      <tr><td><b>Total analisável</b></td><td class="num"><b>${num(c.total_analisavel.arquivos)}</b></td><td class="num"><b>${num(c.total_analisavel.linhas)}</b></td><td></td></tr>
    </table></div>
    <div class="box"><h3>${ic('shield')} Relatório de redação</h3><div class="bb" style="display:grid;gap:8px">
      <div><b>${num(r.segredos)} segredos</b> mascarados: ${esc(r.segredos_detalhe)}</div>
      <div><b>${num(r.dados_pessoais)} dados pessoais</b> mascarados: ${esc(r.dados_pessoais_detalhe)}</div>
      <div class="note">A redação acontece antes de qualquer chamada ao modelo. O valor original nunca é exibido nem exportado.</div>
      <div class="redact-line">${esc(ex.arquivo)}:${ex.linha}  ${esc(ex.antes)}<span class="secret">${ic('lock')} ${esc(ex.segredo)}</span></div>
      <button class="btn sm" data-open="${esc(ex.arquivo)}:${ex.linha}:${ex.linha}" style="justify-self:start">Ver no código</button>
    </div></div>
   </div>
   <div class="two">
    <div class="box"><h3>Idade do código (linhas por década da última alteração)</h3><div class="bb bars">
      ${c.idade.map(i=>`<div class="br"><span>${esc(i.periodo)}</span><i style="width:${i.percentual*2}%"></i><span class="num">${i.percentual}%</span></div>`).join('')}
    </div></div>
    <div class="box"><h3>${ic('user')} Concentração de conhecimento</h3><div class="bb bars">
      ${c.autores.map(a=>`<div class="br"><span class="mono" style="font-size:11.5px">${esc(a.nome)}</span><i style="width:${a.percentual*2}%;${a.alerta?'background:var(--danger)':''}"></i><span class="num">${a.percentual}%</span></div>`).join('')}
      <div class="note">Percentual das linhas cujo último autor é cada pessoa.</div>
    </div></div>
   </div>
  </div>`;
}

function r3(el){
  const c = conteudo(3, S.diff[3]==='v1' ? 1 : S.ver[3]);
  const cols = c.tabelas, ac = c.acoplamento || {}, quente = cols.find(t=>t.acoplamento);
  const dono = quente && quente.dono ? (D.CAP[quente.dono]||{label:quente.dono}).label : null;
  const cell = v => !v?'':v==='Cx'?`<span class="x" title="Escrita fora da capacidade dona da tabela">C</span>`:v==='C*'?`<span class="r" title="Código existe, mas não executa">C*</span>`:/[CUD]/.test(v)?`<span class="w">${v}</span>`:`<span class="r">${v}</span>`;
  const j = c.janela;
  el.innerHTML = toolsBar(3, modeBtns(3,'Tabelas')) + `
   ${quente?`<div class="banner"><span class="bi">${ic('alert')}</span><div><b>Ponto de acoplamento: ${esc(quente.nome)}</b><span class="m">${esc(ac.texto||'')} ${dono?`<b style="display:inline;color:var(--ink)">Dono confirmado: ${esc(dono)}.</b> ${esc(ac.com_dono||'')}`:esc(ac.sem_dono||'')}</span></div></div>`:''}
   <div class="tbl-wrap"><table class="t crud"><thead><tr><th>Programa</th><th>Capacidade</th>${cols.map(t=>`<th class="${t.acoplamento?'hot':''}" style="text-align:center">${esc(t.nome).replace(/_/g,'_<wbr>')}${t.acoplamento&&dono?`<br><span class="chip inh" style="margin-top:3px">dono: ${esc(dono)}</span>`:''}</th>`).join('')}</tr></thead>
   <tbody>${c.programas.map(p=>`<tr><td class="mono"><button class="cite" data-open="${esc(p.id)}.cbl">${esc(p.nome)}</button></td><td>${esc(p.capacidade)}</td>${cols.map(t=>`<td class="c ${t.acoplamento?'hot':''}">${cell(p.acessos[t.id])}</td>`).join('')}</tr>`).join('')}</tbody></table>
   <div class="note" style="margin-top:6px">C = cria · R = lê · U = atualiza · D = remove. Linhas e colunas seguem as capacidades aprovadas na camada 1.</div></div>
   <div class="pane-h" style="padding:6px 18px 0">${esc(j.rotulo)}</div>
   <div class="gantt">
    ${j.passos.map(s=>`<div class="gr"><span class="gl">${esc(s.nome)}</span><div class="track"><div class="bar ${s.desperdicio?'waste':''}" style="left:${s.inicio_min/j.duracao_min*100}%;width:${s.duracao_min/j.duracao_min*100}%" title="${s.duracao_min} min">${s.desperdicio?s.duracao_min+' min sem gravar nada':s.duracao_min+' min'}</div></div></div>`).join('')}
    <div class="axis"><span></span><div class="ticks">${j.marcas.map(m=>`<span>${esc(m)}</span>`).join('')}</div></div>
   </div>`;
}

function r4(el){
  const st = S.rules, c = conteudo(4), cf = c.conflito;
  const lbl = {pend:['pend','Pendente'],ok:['ok','Aprovada'],adj:['adj','Ajustada por humano'],rev:['rev','Requer revisão'],dead:['dead','Inativa'],biz:['biz','Decisão de negócio pendente']};
  const hi = D.RULES.filter(r=>r.conf>=.9 && st[r.id]==='pend').length;
  const sug = c.correcoes_sugeridas || {};
  el.innerHTML = toolsBar(4, modeBtns(4,'Lista')+`<button class="btn sm" data-bulk="1" ${hi?'':'disabled'}>${ic('check')} Aprovar ${hi} com confiança ≥ 0,90</button>`) + `
   ${cf?`<div class="banner"><span class="bi">${ic('alert')}</span><div><b>${esc(cf.titulo)}</b><span class="m">${esc(cf.texto)} Exposição estimada: <b style="display:inline;color:var(--ink)">${esc(cf.exposicao)}</b> <span title="${esc(cf.premissa)}" style="text-decoration:underline dotted;cursor:help">(ver premissa)</span>${cf.consequencia?`, ${esc(cf.consequencia)}`:''}.</span></div></div>`:''}
   <div class="tbl-wrap"><div class="note" style="margin-bottom:8px">Mostrando ${fmt(c.exibidas)} de ${fmt(c.total)} regras, filtradas pelas capacidades aprovadas na camada 1 e pelos componentes da camada 2.</div>
   <table class="t"><thead><tr><th>ID</th><th>Capacidade</th><th style="min-width:170px">Regra em linguagem de negócio</th><th>Origem</th><th>Confiança</th><th>Status</th></tr></thead><tbody>
   ${D.RULES.map(r=>{
     const s = st[r.id]==='pend' && r.review ? 'rev' : st[r.id];
     const cc = r.conf>=.9?'var(--good)':r.conf>=.75?'var(--accent)':'var(--warn)';
     const txt = S.edits[r.id] || r.txt;
     const human = !!S.edits[r.id];
     const [xf,xl] = r.extra ? r.extra.split(':') : [];
     return `<tr class="${r.conflict?'conflict':''} ${s==='rev'?'review':''} ${r._fresh?'fresh':''}" id="row-${r.id}">
       <td class="mono"><b>${r.id}</b></td><td>${esc((D.CAP[r.cap]||{label:r.cap}).label)}</td>
       <td>${esc(txt)}${human?`<div style="margin-top:4px"><span class="chip inh">${ic('user')} validado por humano · ${esc(S.editBy[r.id]||'')}</span></div>`:''}${r.conflict?`<div style="margin-top:4px"><span class="chip danger">conflita com ${esc(r.other)}</span></div>`:''}
       <div class="edit-box" id="edit-${r.id}" hidden><textarea id="ta-${r.id}" aria-label="Texto da regra ${r.id}">${esc(txt)}</textarea>${sug[r.id]?`<div class="sugg"><button type="button" data-fill="${r.id}">${esc(sug[r.id].rotulo)}</button></div>`:''}<div style="display:flex;gap:6px"><button class="btn sm good" data-save="${r.id}">Salvar e aprovar</button><button class="btn sm ghost" data-cancel="${r.id}">Cancelar</button></div></div></td>
       <td><button class="cite" data-open="${r.f}:${r.a}:${r.b}:${r.id}">${r.f.replace('.cbl','')}:${r.a}–${r.b}</button>${r.extra?`<br><button class="cite" style="margin-top:3px" data-open="${xf}:${xl}:${xl}">${r.extra}</button>`:''}</td>
       <td><span class="confbar" title="${r.conf>=.9?'Alta: parser e modelo concordam':r.conf>=.75?'Média: uma fonte de evidência':'Baixa: depende de parâmetro externo'}"><i style="--cc:${human?'var(--good)':cc}"><b style="width:${human?100:r.conf*100}%"></b></i><span class="tnum">${human?'humano':r.conf.toFixed(2).replace('.',',')}</span></span></td>
       <td><span class="status ${lbl[s][0]}">${lbl[s][1]}</span>${s==='pend'||s==='rev'?`<div style="display:flex;gap:4px;margin-top:6px"><button class="btn sm" data-approve="${r.id}" title="Aprovar">${ic('check')}</button><button class="btn sm ghost" data-edit="${r.id}">Editar</button></div>`:''}</td></tr>`;
   }).join('')}</tbody></table></div>`;
  D.RULES.forEach(r=>delete r._fresh);
}

const COR = c => c==='danger'?'var(--danger)':`var(--d-${c})`;
const risk = n => `<span class="risk" title="Risco ${n} de 5">${[1,2,3,4,5].map(i=>`<i class="${i<=n?'on':''}"></i>`).join('')}</span>`;

function r5(el){
  const c = conteudo(5);
  const ref = r => `<span class="chip ref" data-goto="p${r.camada}">${esc(r.rotulo)}</span>`;
  const fatia = f => {
    const regra = f.regra_em_revisao, rr = regra && D.RULES.find(r=>r.id===regra);
    const revisao = regra ? `<span>${S.edits[regra]?`<b style="color:var(--good)">${esc(regra)} validada por humano</b>`:`${esc(regra)} com confiança ${rr?rr.conf.toFixed(2).replace('.',','):''}`}</span>` : '';
    const fa = f.fachada;
    return `<div class="slice" style="--sc:${COR(f.cor)}"><div class="sh"><span class="ty ${esc(f.tipo)}">${esc(f.tipo_rotulo||f.tipo)}</span><b>${esc(f.titulo)}</b>${risk(f.risco)}${f.alerta?`<span class="pill danger">${esc(f.alerta)}</span>`:''}</div>
     <div class="meta">${f.detalhes.map(d=>`<span>${negrito(d)}</span>`).join('')}${revisao}</div>
     ${fa?`<div class="facade"><span class="bx">${esc(fa.canais)}</span>→<span class="bx f">${esc(fa.fachada)}</span>→<span class="bx">${esc(fa.legado)}</span><span class="note">em paralelo com</span><span class="bx f">${esc(fa.moderno)}</span></div>`:''}
     <div class="flist">${f.referencias.map(ref).join('')}</div>
     ${f.convivencia?`<div><button class="btn sm pri" data-modb="1">${ic('git')} Gerar configuração de convivência (Módulo B)</button></div>
     <div id="modb" ${S.modB?'':'hidden'}><div class="yaml">${esc(c.convivencia.configuracao)}</div></div>`:''}</div>`;
  };
  el.innerHTML = toolsBar(5) + `<div class="road">
   <div class="banner info"><span class="bi">${ic('idea')}</span><div><b>${esc(c.aviso.titulo)}</b><span class="m">${esc(c.aviso.texto)}</span></div></div>
   ${c.ondas.map(o=>`<div class="wave"><div class="wl"><b>${esc(o.nome)}</b><span>${esc(o.prazo)}</span></div>
    ${o.fatias.map(fatia).join('')}</div>`).join('\n   ')}
  </div>`;
}

/* ================= resumo final ================= */
export function renderSummary(){
  const c = conteudo(5); if(!c) return;
  const el = paneEl('sum'), r = c.resumo, f = r.funil;
  const appr = Object.values(S.rules).filter(v=>v==='ok'||v==='adj').length;
  const quem = [...new Set(Object.values(S.approved).map(a=>a.quem))].join(', ');
  el.innerHTML = `<div class="summary">
   <div><h1>${esc(r.titulo)}</h1></div>
   <div class="sub">${PH.length} camadas aprovadas por ${esc(quem)} · ${S.auditaveis.length} registros na trilha de auditoria</div>
   <div class="cards">
    ${r.cartoes.map(k=>`<div class="card"${k.premissa?` title="${esc(k.premissa)}"`:''}><div class="v">${esc(k.valor)}</div><div class="l">${esc(k.rotulo)}</div></div>`).join('\n    ')}
   </div>
   <div class="two">
    <div class="box"><h3>Funil de regras</h3><div class="bb funnel">
      <div class="fr"><span>Encontradas</span><i style="width:100%"></i><span class="num">${fmt(f.encontradas)}</span></div>
      <div class="fr"><span>Confiança ≥ 0,90</span><i style="width:${Math.round(f.confianca_alta/f.encontradas*100)}%"></i><span class="num">${fmt(f.confianca_alta)}</span></div>
      <div class="fr"><span>Revisadas nesta sessão</span><i style="width:max(3px, ${(appr/f.encontradas*100).toFixed(2)}%)"></i><span class="num">${appr}</span></div>
      <div class="note">Aprovação em lote só vale para confiança alta. As de confiança baixa exigem revisão individual.</div>
    </div></div>
    <div class="box"><h3>${ic('dl')} Pacote gerado</h3><div class="bb exp">
      ${r.pacote.map(x=>`<div>${ic('file')}${esc(x)}</div>`).join('')}
    </div></div>
   </div>
   <div class="note">Os artefatos seguem para o painel de artefatos (Módulo C) e continuam vivos: quando o código mudar, as camadas afetadas voltam para revisão.</div>
  </div>`;
}
