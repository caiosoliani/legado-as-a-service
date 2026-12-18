/* A jornada na tela. No croqui, `runPhase` e `SCRIPT` executavam o roteiro aqui;
   agora quem trabalha é o servidor, e esta parte só aplica os eventos recebidos
   pelo SSE (spec, seções 4.1 e 5) e envia as ações das pessoas à API.

   Ao abrir a página, a tela relê todos os eventos da execução, sem animação, até
   o ponto atual (retomada). Depois disso, cada evento novo chega ao vivo. */

import { ic, esc, $, $$, store, toast } from './util.js';
import { S, PH, EU, zerar, primeiroNome } from './estado.js';
import { D, limpar, absorverFonte, absorverCamada, conteudo, lowPending } from './dados.js';
import { MAP } from './mapa.js';
import { toolsBar, mapPane, renderPhase, renderSummary } from './camadas.js';
import { push, apagarCamada, fala, concluirPendente, pensou, ferramenta, endTools } from './conversa.js';
import * as P from './paineis.js';
import * as API from './api.js';

const AUDITAVEIS = new Set(['camada_aprovada','camada_ajustada','camada_gerada_de_novo','regra_decidida','regras_aprovadas_em_lote','sugestao_decidida']);
const hora = e => new Date(e.quando).toTimeString().slice(0,5);
const ehEu = e => e.autor===EU.id;
const nomeDe = e => ehEu(e) ? EU.nome : (e.autor_nome || 'outra pessoa');

let canal = null, epoca = 0, alvoDaRetomada = 0;
const dormir = ms => new Promise((res,rej)=>{ const minha=epoca; setTimeout(()=> minha===epoca?res():rej('reiniciada'), ms/(S.speed||1)); });

/* ================= abrir a página ================= */
export async function abrir(){
  telaLimpa();
  const [fonte, atual] = await Promise.all([API.fonteDoExemplo(), API.execucaoAtual()]);
  if(fonte) absorverFonte(fonte);
  P.renderIdentidade(); P.renderTree();
  if(atual && atual.id !== store('descartada')) retomar(atual);
  else P.renderOnb();
}

function telaLimpa(){
  epoca++;
  if(canal){ canal.close(); canal=null; }
  const fonte = D.fonte;
  zerar(); limpar(); if(fonte) absorverFonte(fonte);
  $$('#canvas > .pane').forEach(p=>p.remove());
  $('#stream').innerHTML=''; $('#gate').hidden=true; MAP.reset(); $('#bottom').classList.add('closed');
  push(`<p>Olá${EU.id==='local'?'':', '+esc(primeiroNome(EU.nome))}. Envie um repositório ou use o exemplo para começar. Vou analisar em camadas e parar em cada uma para você revisar.</p>`);
  P.renderTabs(); P.renderSteps(); P.renderKpis(); P.renderStatus(); P.renderBottom(); P.renderTree();
}

/* "Reiniciar a demonstração": a execução atual fica no banco; a próxima é nova. */
export function reiniciar(){
  if(S.exec) store('descartada', S.exec.id);
  telaLimpa(); P.renderOnb();
}

function retomar(atual){
  S.exec = {id:atual.id, velocidade:atual.velocidade};
  S.started = true; S.retomando = true;
  $('#onb').hidden = true;
  alvoDaRetomada = atual.ultimo_evento;
  P.renderStatus();
  conectar();
}

/* A preparação é só visual: o arquivo não sai do navegador nesta fase (seção 4.5). */
export async function iniciar(externo){
  const minha = ++epoca;
  if(externo) toast(`Protótipo: "${externo}" não sai do seu navegador. A jornada segue com o repositório de exemplo.`);
  const etapas = (D.fonte && D.fonte.preparacao) || [];
  P.renderPreparo(externo || `${D.fonte ? D.fonte.nome : ''} (exemplo)`, etapas);
  try{
    for(let i=0;i<etapas.length;i++){
      const r=$('#ir'+i); $('.st',r).innerHTML='<span class="spin"></span>';
      await dormir(650);
      r.classList.add('done'); $('.st',r).innerHTML=`<span style="color:var(--good)">${ic('check')}</span>`; $('.rs',r).textContent=etapas[i].resultado;
    }
    await dormir(400);
  }catch(e){ return; }
  const criada = await API.iniciar(S.speed);
  if(minha!==epoca) return;
  if(!criada){ toast('Não deu para iniciar a análise agora. Tente de novo.'); P.renderOnb(); return; }
  S.exec = {id:criada.id, velocidade:S.speed};
  S.started = true;
  $('#onb').hidden = true;
  P.renderStatus(); P.renderTree();
  conectar();
}

function conectar(){
  const minha = epoca;
  canal = API.eventos(S.exec.id, S.visto, e=>{ if(minha===epoca) receber(e); });
}

function receber(e){
  const aoVivo = e.seq > alvoDaRetomada;
  aplicar(e, aoVivo);
  if(e.seq === alvoDaRetomada) finalizarRetomada();
}

function finalizarRetomada(){
  buscarAuditoria();
  S.retomando = false;
  /* A conversa volta mostrando o fim, como estava antes de fechar. */
  requestAnimationFrame(()=>{ const st=$('#stream'); st.scrollTop=st.scrollHeight; });
  const p = P.lerPreferencias();
  if(!p) return;
  S.mode = p.mode || {};
  S.btab = p.btab || 'ins';
  $('#bottom').classList.toggle('closed', !p.aberto);
  (p.tabs||[]).forEach(t=>P.openCode(t.title));
  if(p.active && S.tabs.find(t=>t.id===p.active)){ S.active=p.active; if(p.active.startsWith('phase:')) S.view=+p.active.split(':')[1]; }
  if(S.view>=0) renderPhase(S.view, {});
  P.renderTabs(); P.renderTree(); P.renderBottom();
}

/* ================= eventos ================= */
export function aplicar(e, aoVivo){
  if(e.seq <= S.visto) return;
  S.visto = e.seq;
  const c = e.conteudo, n = e.camada;
  concluirPendente();
  if(e.tipo!=='ferramenta') endTools();
  if(AUDITAVEIS.has(e.tipo)) S.auditaveis.push({...e, hora:hora(e)});
  const daCamada = S.dentro!==null && n===S.dentro ? n : null;

  switch(e.tipo){
    case 'execucao_iniciada':
      S.started = true;
      if(S.exec) S.exec.velocidade = c.velocidade || S.exec.velocidade;
      break;

    case 'camada_iniciada': {
      if(e.tentativa>1){
        apagarCamada(n);
        S.insights = S.insights.filter(id=>(D.INS[id]||{}).ph!==n);
        S.unk = S.unk.filter(u=>u[0]!==n);
      }
      D.UNK[n] = [];
      S.live=n; S.running=true; S.gateMode='wait'; S.dentro=n;
      $('#gate').hidden=true;
      P.renderSteps(); P.renderStatus();
      push(`Camada ${n} · ${PH[n].short}`, 'phase-div', n);
      const el = P.paneEl('phase:'+n);
      P.openTab('phase:'+n, PH[n].tab, 'phase', false);
      el.classList.toggle('mp', n>1&&n<5);
      if(n>1&&n<5) mapPane(el, n, {working:['','','Mapeando o interior de cada capacidade','Seguindo os dados entre as peças','Lendo as regras dentro dos programas'][n], to:n===2?'root':null});
      else el.innerHTML = toolsBar(n) + `<div style="padding:34px 20px;font-size:19px;display:flex;gap:12px;align-items:center"><span class="working" style="position:static;transform:none;font-size:18px"><span class="spin"></span>${['Inventariando o repositório','Mapeando as capacidades do sistema','','','','Montando o plano de modernização'][n]}</span></div>`;
      P.renderBottom();
      break;
    }

    case 'agente_disse':
      push(fala(c), 'agent', daCamada);
      if(S.ajustando!==null){ const k=S.ajustando; S.ajustando=null; S.running=false; S.gateMode='wait'; P.showGate(k); }
      break;

    case 'agente_pensou':
      pensou(c, aoVivo, daCamada);
      break;

    case 'ferramenta':
      ferramenta(c, aoVivo, daCamada);
      S.log.push([hora(e), `${c.nome} ${c.argumento}`]);
      if(S.btab==='act') P.renderBottom();
      break;

    case 'sugestao': {
      const s = D.INS[c.id] = {ph:c.camada, ty:c.tipo, t:c.titulo, b:c.descricao, ref:c.referencia, risk:c.risco, eff:c.esforco};
      if(!S.insights.includes(c.id)){ S.insights.push(c.id); S.newIns++; }
      push(`<div class="callout idea"><span class="h">${ic('idea')} Oportunidade <span class="ty ${esc(s.ty)}">${s.ty==='Replicar'?'Replicar dados':esc(s.ty)}</span></span><span>${esc(s.t)}</span><span class="note">Adicionada ao painel de sugestões.</span></div>`, 'agent', daCamada);
      P.renderBottom(true);
      break;
    }

    case 'incerteza':
      S.unk.push([n==null?Math.max(0,S.live):n, c.texto]);
      if(daCamada!==null) D.UNK[n].push(c.texto);
      P.renderBottom();
      break;

    case 'camada_pronta':
      absorverCamada(n, c.versao, c.conteudo);
      S.ver[n]=c.versao; S.running=false; S.shown[n]=true; S.dentro=null;
      indicadores(c.conteudo);
      if(n===4) D.RULES.forEach(r=>{ S.rules[r.id] = r.dead?'dead':r.conflict?'biz':'pend'; });
      renderPhase(n, {animate:aoVivo, zoom:n>0});
      P.renderSteps(); P.renderKpis(); P.renderStatus(); P.renderTree();
      P.showGate(n);
      break;

    case 'camada_aprovada':
      S.approved[n] = {when:hora(e), quem:nomeDe(e), versao:c.versao, hash:null};
      (c.regras_aprovadas||[]).forEach(id=>{ S.rules[id]='ok'; });
      P.gateAprovado(n);
      push(`${ic('check')} Aprovada por ${ehEu(e)?'você':esc(nomeDe(e))} às ${hora(e)}.`, 'user');
      if(n===4){ contarAprovadas(); renderPhase(4,{}); }
      P.renderSteps(); P.renderBottom(); P.renderKpis();
      renderPhase(n,{});
      if(n===1) MAP.go('root');
      if(aoVivo) buscarAuditoria();
      break;

    case 'execucao_concluida':
      S.finished=true; S.live=6;
      $('#gate').hidden=true;
      renderSummary(); P.openTab('sum','Resumo do mapeamento','sum',false);
      P.renderStatus(); P.renderSteps();
      break;

    case 'camada_ajustada': {
      absorverCamada(n, c.versao, c.conteudo);
      S.ver[n]=c.versao; S.diff[n]='diff'; S.running=false; S.gateMode='wait'; S.ajustando=null;
      indicadores(c.conteudo);
      renderPhase(n, {animate:aoVivo});
      if(n===2){ const mudou = componentesMudados(); if(mudou) MAP.go(MAP.homeCap(mudou)); }
      P.renderBottom(); P.showGate(n);
      if(aoVivo) buscarAuditoria();
      break;
    }

    case 'camada_gerada_de_novo':
      if(c.nova){ absorverCamada(n, c.versao, c.conteudo); S.ver[n]=c.versao; }
      S.regerando=null; S.running=false; S.gateMode='wait';
      renderPhase(n, {animate:aoVivo}); P.showGate(n);
      P.renderBottom();
      if(aoVivo) buscarAuditoria();
      break;

    case 'regra_decidida': {
      const id = c.regra, r = D.RULES.find(x=>x.id===id);
      if(c.decisao==='corrigir'){ S.edits[id]=c.texto; S.editBy[id]=nomeDe(e); S.rules[id]='adj'; if(r&&aoVivo) r._fresh=true; }
      else S.rules[id]='ok';
      contarAprovadas();
      renderPhase(4,{}); P.renderKpis(); P.renderBottom();
      if(c.decisao==='corrigir') push(`Corrigi a ${esc(id)}: ${esc(c.texto)}`,'user');
      if(S.live===4 && !S.approved[4]) P.showGate(4);
      if(aoVivo) buscarAuditoria();
      break;
    }

    case 'regras_aprovadas_em_lote':
      c.regras.forEach(id=>{ S.rules[id]='ok'; const r=D.RULES.find(x=>x.id===id); if(r&&aoVivo) r._fresh=true; });
      contarAprovadas();
      renderPhase(4,{}); P.renderBottom();
      if(aoVivo) buscarAuditoria();
      break;

    case 'sugestao_decidida':
      S.insState[c.sugestao] = c.decisao==='guardada'?'kept':'dropped';
      P.renderBottom();
      if(aoVivo) buscarAuditoria();
      break;

    case 'pergunta':
      push(esc(c.texto),'user');
      if(c.ajuste!=null){
        S.ajustando=c.ajuste; S.gateMode='working'; S.running=true; P.renderSteps();
        P.gateTrabalhando('Incorporando o ajuste e regenerando só o que foi afetado…');
      }
      break;

    case 'pergunta_especialista':
      S.especialista.push(c.texto);
      P.renderBottom();
      break;

    case 'convivencia_gerada': {
      S.modB=true; const m=$('#modb'); if(m) m.hidden=false;
      break;
    }
  }
}

function indicadores(c){
  const i = c.indicadores || {};
  if(i.mapeado!=null) S.kpi.mapped = i.mapeado;
  if(i.regras!=null) S.kpi.rules = i.regras;
}
function contarAprovadas(){ S.kpi.approved = Object.values(S.rules).filter(v=>v==='ok'||v==='adj').length; }

function componentesMudados(){
  const a=conteudo(2,1), b=conteudo(2);
  if(!a||!b) return null;
  const k = b.componentes.find(x=>JSON.stringify(x)!==JSON.stringify(a.componentes.find(y=>y.id===x.id)));
  return k ? k.id : null;
}

/* Os hashes da cadeia vêm do servidor; a tela só mostra os 6 primeiros caracteres. */
async function buscarAuditoria(){
  if(!S.exec) return;
  const id = S.exec.id, lista = await API.auditoria(id);
  if(!lista || !S.exec || S.exec.id!==id) return;
  S.hashes = lista.map(r=>r.hash_curto);
  S.auditaveis.forEach((e,i)=>{ if(e.tipo==='camada_aprovada' && S.approved[e.camada]) S.approved[e.camada].hash = S.hashes[i]; });
  const feita = $('#gate .done-line');
  if(feita){ const n = Math.max(...Object.keys(S.approved).map(Number)); P.gateAprovado(n); }
  P.renderBottom();
}

/* ================= ações das pessoas ================= */
async function agir(caminho, corpo){
  if(!S.exec) return null;
  const r = await API.agir(S.exec.id, caminho, {...(corpo||{}), ultimo_evento:S.visto});
  if(r.status===409) toast(r.dados && r.dados.camada!=null ? 'O agente ainda está trabalhando nesta camada.' : 'Outra aba ou pessoa agiu antes. A tela foi atualizada.');
  else if(!r.ok) toast('Não deu para fazer isso agora.');
  return r;
}

export async function aprovarCamada(n){
  if(!S.started || S.running || S.approved[n] || n!==S.live || S.enviando) return;
  if(n===4 && lowPending().length){ toast('Decida cada regra com confiança abaixo de 0,90 antes de aprovar esta camada.'); return; }
  S.enviando = true;
  try{ await agir(`/camadas/${n}/aprovar`); } finally { S.enviando = false; }
}
export function ajustar(n, texto){ return agir(`/camadas/${n}/ajustar`, {pedido:texto}); }
export async function gerarDeNovo(n){
  S.regerando=n; S.gateMode='working'; S.running=true; P.renderSteps();
  P.gateTrabalhando('Gerando de novo com outra semente…');
  const r = await agir(`/camadas/${n}/gerar-de-novo`);
  if(!r || !r.ok){ S.regerando=null; S.running=false; S.gateMode='wait'; P.showGate(n); }
}
export const aprovarRegra = id => agir(`/regras/${encodeURIComponent(id)}/decisao`, {decisao:'aprovar'});
export const corrigirRegra = (id, texto) => agir(`/regras/${encodeURIComponent(id)}/decisao`, {decisao:'corrigir', texto});
export const aprovarEmLote = () => agir('/regras/lote');
export const decidirSugestao = (id, guardar) => agir(`/sugestoes/${encodeURIComponent(id)}/decisao`, {guardar});
export const gerarConvivencia = () => agir('/convivencia');
export const perguntar = texto => agir('/perguntas', {texto});
export async function perguntarEspecialista(texto){
  const r = await agir('/especialista', {texto});
  if(r && r.ok) toast('Pergunta enviada ao especialista do domínio. A resposta vira evidência citada.');
}
