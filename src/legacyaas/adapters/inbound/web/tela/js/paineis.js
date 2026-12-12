/* Painéis em volta do canvas: stepper, indicadores, barra de status, árvore,
   abas, código, painel inferior, gate, entrada, paleta, tema e apresentação.
   Movidos do croqui; os textos do exemplo vêm da fonte e das camadas. */

import { ic, esc, $, $$, fmt, store } from './util.js';
import { rings, sceneSvg } from './desenho.js';
import { S, PH, EU, iniciais } from './estado.js';
import { D, conteudo, lowPending, ruleById } from './dados.js';
import { MAP, DOM } from './mapa.js';
import { aprovarCamada, iniciar, reiniciar } from './jornada.js';

/* ================= stepper, indicadores e status ================= */
function stepState(n){
  if(S.approved[n]) return 'done';
  if(n===S.live) return S.running?'current':'current review';
  return 'locked';
}
export function renderSteps(){
  $('#steps').innerHTML = PH.map(p=>{
    const st = stepState(p.n);
    let line = 'Bloqueada';
    if(S.approved[p.n]) line = 'Aprovada';
    else if(p.n===S.live) line = S.running ? 'Analisando…' : 'Em revisão';
    const cls = `step ${st} ${S.view===p.n?'viewing':''}`;
    return `<button class="${cls}" data-step="${p.n}" ${st==='locked'?'aria-disabled="true"':''} title="${esc(p.q)}">${rings(p.n, st.split(' ')[0])}<span class="t"><span class="n">Camada ${p.n}</span><span class="nm">${p.short}</span><span class="st">${line}</span></span></button>`;
  }).join('');
}
export function renderKpis(){
  const k=S.kpi;
  $('#kpis').innerHTML = `
   <div class="kpi" title="Percentual das linhas de código atribuídas a uma capacidade aprovada. Nunca chega a 100%: o restante fica visível como não resolvido."><span class="v">${k.mapped}%</span><span class="l">mapeado</span></div>
   <div class="kpi" title="Regras extraídas / aprovadas por humano"><span class="v">${k.rules?fmt(k.rules):'—'}</span><span class="l">regras · ${k.approved} aprovadas</span></div>
   <div class="kpi" title="Sugestões guardadas no backlog de modernização"><span class="v">${Object.values(S.insState).filter(v=>v==='kept').length}</span><span class="l">no backlog</span></div>`;
  $('#covTxt').textContent = k.mapped+'%';
  $('#covBar').style.width = k.mapped+'%';
}
export function renderStatus(){
  const p = PH[Math.max(0,Math.min(5,S.live))], c0 = conteudo(0), r = c0 && c0.redacao;
  $('#statusbar').innerHTML = `
   <span>${S.started? (S.finished?'Mapeamento concluído':`Camada ${p.n} · ${p.short}`) : 'Aguardando repositório'}</span>
   <span title="Nada foi enviado ao modelo antes da redação">${ic('shield')} ${S.started&&r?`${fmt(r.segredos)} segredos · ${fmt(r.dados_pessoais)} dados pessoais mascarados · 0 enviados ao modelo`:'Redação ativa'}</span>
   <span class="sp"></span>
   <span title="Uma análise real deste porte leva cerca de 40 minutos">Acelerado para a demo: o real leva cerca de 40 min</span>
   <span><label for="speed">Velocidade</label> <select id="speed">${[1,2,4].map(v=>`<option value="${v}" ${S.speed==v?'selected':''}>${v}×</option>`).join('')}</select></span>
   <span>${esc(EU.nome)} · ${esc(EU.cargo.split(' ')[0])}</span>`;
  /* A velocidade vale para a próxima execução: o servidor guarda a de cada uma. */
  $('#speed').onchange = e => { S.speed=+e.target.value; store('speed',S.speed); };
}
export function renderIdentidade(){
  const av = $('.titlebar .avatar'); av.textContent = iniciais(EU.nome); av.title = `${EU.nome} · ${EU.cargo}`;
  const f = D.fonte;
  if(f){
    $('#crumbs b').textContent = f.nome;
    $('.explorer .pane-h span').textContent = `Arquivos do ${f.nome}`;
    $('.explorer .pane-h .pill').textContent = f.ramo;
    $('.repo-sum > div').innerHTML = `<b class="tnum">${esc(f.resumo.arquivos)}</b> arquivos · <b class="tnum">${esc(f.resumo.linhas)}</b> linhas · ${f.resumo.adaptadores} adaptadores`;
  }
}

/* ================= explorer ================= */
export function renderTree(hl){
  hl = hl || [];
  if(!D.fonte){ return; }
  const out=[];
  out.push(`<div class="row dir">${ic('folder')}<span class="nm">${esc(D.fonte.nome)}</span></div>`);
  D.TREE.forEach(f=>{
    out.push(`<div class="row dir ind1">${ic('folder')}<span class="nm">${esc(f.d)}</span></div>`);
    f.files.forEach(([nm,d,hot,red])=>{
      const ext = nm.split('.').pop().toUpperCase();
      const on = S.tabs.find(t=>t.id==='code:'+nm && t.id===S.active);
      out.push(`<div class="row ind2 ${hl.includes(nm)?'hl':''} ${on?'open':''}" data-file="${esc(nm)}" tabindex="0"><span class="dot" style="background:${DOM[d]}"></span><span class="nm">${esc(nm)}</span><span class="tag">${red?`<span title="Contém segredo mascarado" style="color:var(--muted)">${ic('lock')}</span>`:''}${hot&&S.live>=2?`<span title="Hotspot de risco" style="color:var(--danger)">${ic('flame')}</span>`:''}<span class="lang">${ext}</span></span></div>`);
    });
    if(f.more) out.push(`<div class="row ind2"><span class="nm more">+ ${fmt(f.more)} arquivos</span></div>`);
  });
  $('#tree').innerHTML = out.join('');
}

/* ================= abas e painéis do canvas ================= */
export function paneEl(id){
  let el = document.getElementById('pane-'+id.replace(/[^a-z0-9]/gi,'_'));
  if(!el){ el=document.createElement('div'); el.className='pane'; el.id='pane-'+id.replace(/[^a-z0-9]/gi,'_'); $('#canvas').appendChild(el); }
  return el;
}
export function openTab(id, title, kind, closable){
  if(!S.tabs.find(t=>t.id===id)) S.tabs.push({id,title,kind,closable});
  S.active=id;
  if(id.startsWith('phase:')) S.view = +id.split(':')[1];
  renderTabs();
}
export function renderTabs(){
  const vis = S.tabs.filter(t=>t.closable||t.kind==='sum'||t.id==='phase:'+S.view); $('#tabs').hidden = vis.length<2;
  $('#tabs').innerHTML = vis.map(t=>`<button class="tab ${t.id===S.active?'on':''}" role="tab" data-tab="${esc(t.id)}">${ic(t.kind==='code'?'file':t.kind==='sum'?'check':'cap')}<span>${esc(t.title)}</span>${t.closable?`<span class="x" data-close="${esc(t.id)}" title="Fechar">×</span>`:''}</button>`).join('');
  $$('#canvas > .pane').forEach(p=>p.hidden=true);
  if(S.active){ const ap=paneEl(S.active); ap.hidden=false; const sl=$('.mapslot',ap); if(sl) MAP.mount(sl); }
  renderSteps();
  guardarPreferencias();
}

/* Abas abertas, aba ativa, painel inferior e formas de ver ficam no navegador. */
export function guardarPreferencias(){
  /* Durante a releitura a tela ainda não está como a pessoa deixou: não grava. */
  if(!S.exec || S.retomando) return;
  store('tela-'+S.exec.id, JSON.stringify({tabs:S.tabs.filter(t=>t.kind==='code'), active:S.active, btab:S.btab,
    aberto:!$('#bottom').classList.contains('closed'), mode:S.mode}));
}
export function lerPreferencias(){
  try{ return JSON.parse(store('tela-'+S.exec.id)||'null'); }catch(e){ return null; }
}

/* ================= código ================= */
const KW = new Set('IF ELSE END-IF MOVE TO PERFORM COMPUTE EVALUATE WHEN OTHER END-EVALUATE EXEC SQL END-EXEC SELECT INTO FROM WHERE AND INSERT VALUES ADD DIVIDE BY GIVING ROUNDED CALL USING GO STOP RUN PIC VALUE ZEROS JOB EXEC PGM DD DSN DISP SHR COUNT CURRENT DATE'.split(' '));
function hlLine(line){
  const t = line.trim();
  if(t.startsWith('*') || t.startsWith('//*')) return `<span class="tk-c">${esc(line)}</span>`;
  return esc(line).replace(/(&#39;[^&]*?&#39;|\[SEGREDO-\d+\]|\bTB_[A-Z_]+\b|\b\d+(?:\.\d+)?\b|\b[A-Z][A-Z0-9-]*\b)/g, m=>{
    if(m.startsWith('&#39;')) return `<span class="tk-s">${m}</span>`;
    if(m.startsWith('[SEGREDO')) return `<span class="secret" title="Segredo mascarado antes da análise. O valor original não é exibido.">${ic('lock')} ${m.slice(1,-1)}</span>`;
    if(m.startsWith('TB_')) return `<span class="tk-t">${m}</span>`;
    if(/^\d/.test(m)) return `<span class="tk-n">${m}</span>`;
    if(KW.has(m)) return `<span class="tk-k">${m}</span>`;
    return m;
  });
}
export function openCode(file, a, b, ruleId){
  const id='code:'+file;
  const c = D.CODE[file];
  const el = paneEl(id);
  if(!c){
    el.innerHTML = `<div class="code"><div class="meta">${ic('file')} <b>${esc(file)}</b><span class="pill mute">indexado</span></div><div style="padding:16px;font-family:var(--f-ui);color:var(--muted);max-width:60ch">Arquivo indexado e analisado. No protótipo, só os trechos citados pelas regras e diagramas estão disponíveis para leitura.</div></div>`;
  } else {
    const lines = c.src.split('\n');
    const r = ruleId ? ruleById(ruleId) : null;
    const out = lines.map((ln,i)=>{
      const no = c.start+i;
      const inR = a && no>=a && no<=b;
      let lens='';
      if(r && no===a) lens = `<div class="cl"><span></span><span></span><div class="lens"><b>${r.id}</b> · ${esc(r.txt.slice(0,70))}${r.txt.length>70?'…':''} · confiança ${r.conf.toFixed(2).replace('.',',')} · <span class="status ${S.rules[r.id]==='ok'||S.rules[r.id]==='adj'?'ok':'pend'}">${S.rules[r.id]==='ok'||S.rules[r.id]==='adj'?'aprovada':'pendente'}</span></div></div>`;
      return lens + `<div class="cl ${inR?'hl':''}" ${no===a?'id="hl-start"':''}><span class="ln">${no}</span><span class="gut"></span><span>${hlLine(ln)}</span></div>`;
    }).join('');
    el.innerHTML = `<div class="code"><div class="meta">${ic('file')} <b class="mono">${esc(c.path)}</b><span>${fmt(c.loc)} linhas</span><span>Autor dominante: ${esc(c.author)}</span>${a?`<span class="pill acc">linhas ${a}–${b}</span>`:''}<span class="note">Trecho exibido: linhas ${c.start}–${c.start+lines.length-1}</span></div>${c.start>1?`<div class="cl"><span class="ln">⋮</span><span></span><span></span></div>`:''}${out}<div class="cl"><span class="ln">⋮</span><span></span><span></span></div></div>`;
  }
  openTab(id, file, 'code', true);
  renderTree([file]);
  const hs = $('#hl-start', el); if(hs) setTimeout(()=>hs.scrollIntoView({block:'center'}),30);
}

/* ================= painel inferior ================= */
const TIPO = t => t==='Replicar'?'Replicar dados':t;
function linhaDeAuditoria(e){
  const c=e.conteudo, n=e.camada;
  switch(e.tipo){
    case 'camada_aprovada': return `Aprovou a camada ${n} · ${PH[n].name}${c.versao>1?` (v${c.versao})`:''}`;
    case 'camada_ajustada': return `Ajustou a camada ${n}: "${c.pedido.slice(0,60)}"`;
    case 'camada_gerada_de_novo': return `Gerou de novo a camada ${n}${c.nova?` (v${c.versao})`:', sem mudança'}`;
    case 'regra_decidida': return c.decisao==='corrigir'?`Corrigiu e aprovou ${c.regra}`:`Aprovou ${c.regra}`;
    case 'regras_aprovadas_em_lote': return `Aprovou em lote ${c.regras.length} regras com confiança ≥ 0,90 (amostra de 2 conferida)`;
    case 'sugestao_decidida': return c.decisao==='guardada'?`Guardou no backlog: ${(D.INS[c.sugestao]||{}).t||c.sugestao}`:`Descartou: ${(D.INS[c.sugestao]||{}).t||c.sugestao}`;
  }
  return e.tipo;
}
export function renderBottom(flagNew){
  const extras = S.especialista.filter(t=>!S.unk.some(u=>u[1]===t));
  $('#cIns').textContent = S.insights.length; const shut=$('#bottom').classList.contains('closed'); $('#cIns').classList.toggle('new', S.newIns>0 && (shut||S.btab!=='ins'));
  $('#cUnk').textContent = S.unk.length+extras.length; $('#cAud').textContent = S.auditaveis.length;
  $$('.btab').forEach(b=>b.classList.toggle('on', b.dataset.b===S.btab));
  const B = $('#bbody');
  if(S.btab==='ins'){
    if(!shut){ S.newIns=0; $('#cIns').classList.remove('new'); }
    if(!S.insights.length){ B.innerHTML='<div class="empty">As sugestões de modernização aparecem aqui conforme a análise avança, desde a primeira camada.</div>'; }
    else B.innerHTML = `<div class="ins-list">${S.insights.slice().reverse().map((id,i)=>{const s=D.INS[id];const st=S.insState[id];
      return `<div class="ins ${flagNew&&i===0?'newin':''} ${st||''}"><div class="top"><span class="ty ${esc(s.ty)}">${esc(TIPO(s.ty))}</span><span class="pill mute">camada ${s.ph}</span><span class="risk" title="Risco ${s.risk} de 5" style="margin-left:auto">${[1,2,3,4,5].map(k=>`<i class="${k<=s.risk?'on':''}"></i>`).join('')}</span><span class="pill mute">esforço ${esc(s.eff)}</span></div><b>${esc(s.t)}</b><span style="color:var(--muted)">${esc(s.b)}</span>
      <div class="acts">${st==='kept'?`<span class="chip inh">${ic('check')} no backlog</span>`:st==='dropped'?`<span class="chip mute">descartada</span>`:`<button class="btn sm" data-keep="${id}">Guardar no backlog</button><button class="btn sm ghost" data-drop="${id}">Descartar</button>`}</div></div>`;}).join('')}</div>`;
  } else if(S.btab==='unk'){
    const linha = ([n,u]) => `<div class="a"><span class="pill demo">camada ${n}</span><span>${esc(u)}</span>${S.especialista.includes(u)?'<span class="note">aguardando resposta do especialista</span>':`<button class="btn sm ghost" data-ask="${esc(u)}">Perguntar a um especialista</button>`}</div>`;
    B.innerHTML = S.unk.length+extras.length ? `<div class="audit">${S.unk.map(linha).join('')}${extras.map(t=>`<div class="a"><span class="pill demo">especialista</span><span>${esc(t)}</span><span class="note">aguardando resposta do especialista</span></div>`).join('')}</div>` : '<div class="empty">O agente lista aqui o que não conseguiu resolver sozinho. Nada fica escondido.</div>';
  } else if(S.btab==='act'){
    B.innerHTML = S.log.length ? `<div class="log">${S.log.slice(-200).reverse().map(([t,x])=>`<div><span class="ts">${t}</span>  ${esc(x)}</div>`).join('')}</div>` : '<div class="empty">Nenhuma ação ainda.</div>';
  } else {
    B.innerHTML = S.auditaveis.length ? `<div class="audit">${S.auditaveis.map((e,i)=>[e,i]).reverse().map(([e,i])=>{
      const agente = e.autor==='agente', nome = agente?'Agente de mapeamento':(e.autor_nome||EU.nome), cargo = agente?'':(e.autor_cargo||'');
      return `<div class="a"><span class="avatar" style="width:22px;height:22px;font-size:9.5px">${agente?'IA':esc(iniciais(nome))}</span><span>${esc(linhaDeAuditoria(e))} <span class="note">· ${esc(nome)}${cargo?` · ${esc(cargo)}`:''}</span></span><span class="mono note">${e.hora} · #${S.hashes[i]||'······'}</span></div>`;
    }).join('')}</div>` : '<div class="empty">Cada aprovação e ajuste fica registrado aqui, com autor, hora e versão do artefato.</div>';
  }
  renderKpis();
}

/* ================= gate ================= */
export function showGate(n){
  const g=D.GATE[n]; const el=$('#gate');
  if(!g) return;
  el.hidden=false;
  const low = n===4 ? lowPending() : [], blocked = low.length>0;
  const unk = D.UNK[n]||[];
  let body = '';
  if(S.gateMode==='adjust'){
    body = `<label for="adjTxt" style="font-size:12px;font-weight:600">O que devo ajustar? Use @ para citar um elemento.</label>
      <div class="sugg">${(g.adj||[]).map((a,i)=>`<button type="button" data-adjfill="${i}">${esc(a)}</button>`).join('')}</div>
      <textarea id="adjTxt" placeholder="Ex.: ${esc((g.adj||[''])[0])}"></textarea>
      <div class="acts"><button class="btn pri" data-adjsend="1">Aplicar ajuste</button><button class="btn ghost" data-adjcancel="1">Cancelar</button></div>`;
  } else if(S.gateMode==='regen'){
    body = `<div class="unk" style="background:var(--danger-soft)"><span>Gerar de novo descarta a versão atual desta camada. As aprovações anteriores ficam como estão.</span></div><div class="acts"><button class="btn" style="border-color:var(--danger);color:var(--danger)" data-regenok="1">Gerar de novo</button><button class="btn ghost" data-adjcancel="1">Cancelar</button></div>`;
  } else {
    body = `<div class="acts"><button class="btn good" data-approve-phase="${n}" ${blocked?'disabled':''} title="Ctrl+Enter">${ic('check')} ${esc(g.cta)}</button>
      ${n===4?(blocked?`<button class="btn" data-edit="${low[0].id}">Revisar ${low[0].id}</button>`:''):g.adj?`<button class="btn" data-adjust="1">Ajustar</button>`:''}
      ${n>0&&n<4?`<button class="btn ghost" data-regen="1">Gerar de novo</button>`:''}</div>
      ${blocked?`<div class="note" style="color:var(--warn)">${low.length===1?`Falta decidir a ${low[0].id}`:`Faltam ${low.length} regras com confiança abaixo de 0,90 (${low.map(r=>r.id).join(', ')})`}. Aprove ou corrija cada uma na tabela antes de aprovar a camada. Aprovação em lote só vale para confiança alta.</div>`:''}`;
  }
  el.innerHTML = `<div class="gt">${ic('eye')} Camada ${n} · ${esc(g.t)} ${S.ver[n]>1?`<span class="pill acc">v${S.ver[n]}</span>`:''}</div>
    <ul>${g.b.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>
    <div style="display:flex;align-items:center;gap:8px;font-size:12px"><span>Confiança do agente</span><span class="confbar"><i style="--cc:var(--accent)"><b style="width:${g.conf*100}%"></b></i><b class="tnum">${Math.round(g.conf*100)}%</b></span></div>
    ${unk.length?`<details class="unk"><summary>O que ainda não sei (${unk.length})</summary>${unk.map(u=>`<span>· ${esc(u)}</span>`).join('')}</details>`:''}
    ${body}`;
  $('#stream').scrollTop=$('#stream').scrollHeight;
  renderSteps();
}
export function gateTrabalhando(texto){
  $('#gate').innerHTML = `<div class="note" style="display:flex;gap:8px;align-items:center"><span class="spin"></span> ${esc(texto)}</div>`;
}
export function gateAprovado(n){
  const a = S.approved[n]; if(!a) return;
  $('#gate').innerHTML = `<div class="done-line">${ic('check')} Camada ${n} aprovada por ${esc(a.quem)} às ${a.when} · #${a.hash||'······'}</div>`;
}

/* ================= entrada ================= */
export function renderOnb(){
  $('#onb').hidden=false;
  $('#onbIn').innerHTML = `
   <div><h1>A IA mapeia o seu legado. Você valida cada camada.</h1><p class="lede">Envie o código e receba o sistema mapeado em camadas, do mapa do negócio até a linha de código. O que é hipótese aparece só em traço; o que você aprova é preenchido. Segredos e dados pessoais são mascarados antes de qualquer IA.</p></div>
   <div class="desk">
    <div class="drop" id="drop" tabindex="0" role="button" aria-label="Enviar arquivo .zip">${sceneSvg()}<div><div class="big">Solte aqui o .zip do sistema</div><div class="small">ou clique para escolher. Até 2 GB; na versão Enterprise o código fica no seu perímetro.</div></div></div>
    <div class="startc">
     <div class="sample2"><div><h2>SIGECC, conta corrente do Banco Cordilheira</h2><p>Escrito em 1989, sobreviveu a três fusões e a uma reescrita abandonada. Quem entende o sistema inteiro se aposenta em 14 meses.</p></div>
      <div class="facts"><div class="fact"><div class="v">1,18 mi</div><div class="l">linhas de código</div></div><div class="fact"><div class="v">37 anos</div><div class="l">em produção</div></div><div class="fact"><div class="v">1</div><div class="l">especialista</div></div><div class="fact"><div class="v">0</div><div class="l">documentos atualizados</div></div></div>
      <button class="btn pri" id="useSample">Abrir este exemplo fictício</button></div>
     <form class="git" id="gitForm"><label for="gitUrl">Ou conecte um repositório git</label><div class="inrow"><input id="gitUrl" placeholder="https://git.suaempresa.com.br/core.git" autocomplete="off"><select id="gitBranch" aria-label="Branch"><option>main</option><option>release/2026.11</option></select><button class="btn" type="submit" style="height:42px">Conectar</button></div>
      <div class="vault">${ic('lock')} A credencial vem do cofre da empresa. Nunca pedimos senha aqui.</div></form>
    </div>
   </div>
   <div class="adapters"><span>Linguagens suportadas:</span>${[['COBOL','pre'],['JCL','reg'],['DB2 DDL','trb'],['CICS BMS','rel']].map(([a,c])=>`<span class="ad"><i style="--pc:var(--d-${c})"></i>${a}</span>`).join('')}<span class="soon">Em breve: PL/I, Natural, RPG, Delphi e VB6. Cada linguagem entra como um adaptador.</span></div>`;
  /* O arquivo enviado não sai do navegador nesta fase (spec, seção 4.5). */
  $('#useSample').onclick = ()=>iniciar(null);
  const drop=$('#drop');
  drop.onclick = ()=>$('#fileIn').click();
  drop.onkeydown = e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); $('#fileIn').click(); } };
  drop.ondragover = e=>{ e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = ()=>drop.classList.remove('over');
  drop.ondrop = e=>{ e.preventDefault(); drop.classList.remove('over'); const f=e.dataTransfer.files[0]; iniciar(f?f.name:'arquivo'); };
  $('#fileIn').onchange = e=>{ const f=e.target.files[0]; if(f) iniciar(f.name); };
  $('#gitForm').onsubmit = e=>{ e.preventDefault(); const u=$('#gitUrl').value.trim(); iniciar(u||'repositório git'); };
}
export function renderPreparo(nome, etapas){
  $('#onbIn').innerHTML = `<div class="ingest">${sceneSvg()}<h2>Preparando ${esc(nome)}</h2><div class="note">Processamento real de um sistema deste porte: cerca de 40 minutos. Aqui está acelerado.</div>${etapas.map((s,i)=>`<div class="irow" id="ir${i}"><span class="st"><span class="dot" style="background:var(--line)"></span></span><span>${esc(s.etapa)}</span><span class="rs"></span></div>`).join('')}</div>`;
}

/* ================= paleta ================= */
function commands(){
  const c=[
    ['Aprovar a camada atual','Ctrl+Enter',()=>aprovarCamada(S.live)],
    ['Alternar tema claro/escuro','',toggleTheme],
    ['Modo apresentação','',togglePresent],
    ['Reiniciar a demonstração','',reiniciar]
  ];
  Object.keys(D.CODE).forEach(f=>c.push([`Abrir ${f}`,'arquivo',()=>openCode(f)]));
  if(S.live>=4) D.RULES.forEach(r=>c.push([`Ir para ${r.id} · ${r.txt.slice(0,48)}…`,'regra',()=>openCode(r.f,r.a,r.b,r.id)]));
  PH.forEach(p=>{ if(S.approved[p.n]||p.n===S.live) c.push([`Ver camada ${p.n} · ${p.name}`,'camada',()=>openTab('phase:'+p.n,p.tab,'phase',false)]); });
  return c;
}
let palSel=0, palItems=[];
export function openPalette(){ $('#paletteBg').hidden=false; $('#palIn').value=''; filterPal(); $('#palIn').focus(); }
export function closePalette(){ $('#paletteBg').hidden=true; }
export function filterPal(){
  const q=$('#palIn').value.toLowerCase();
  palItems = commands().filter(c=>c[0].toLowerCase().includes(q)).slice(0,10); palSel=0; drawPal();
}
function drawPal(){ $('#palList').innerHTML = palItems.map((c,i)=>`<div class="it ${i===palSel?'on':''}" data-pi="${i}">${esc(c[0])}<span>${esc(c[1])}</span></div>`).join('') || '<div class="it">Nenhum comando</div>'; }
export function palKey(e){
  if(e.key==='ArrowDown'){ palSel=Math.min(palItems.length-1,palSel+1); drawPal(); e.preventDefault(); }
  else if(e.key==='ArrowUp'){ palSel=Math.max(0,palSel-1); drawPal(); e.preventDefault(); }
  else if(e.key==='Enter'){ const c=palItems[palSel]; closePalette(); c&&c[2](); }
  else if(e.key==='Escape') closePalette();
}
export function palPick(i){ const c=palItems[i]; closePalette(); c&&c[2](); }

/* ================= tema e apresentação ================= */
export function toggleTheme(){
  const cur = document.documentElement.getAttribute('data-theme') || (matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
  const nx = cur==='dark'?'light':'dark';
  document.documentElement.setAttribute('data-theme', nx); store('theme',nx);
}
export function togglePresent(){
  $('#app').classList.toggle('present');
  const on=$('#app').classList.contains('present');
  document.documentElement.style.setProperty('--scale', on?1.1:1);
  $('#btnPresent').classList.toggle('on',on);
}
