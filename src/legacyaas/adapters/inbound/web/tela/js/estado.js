/* Estado da tela. É a soma dos eventos recebidos do servidor (spec, seção 4.1),
   mais preferências de tela que ficam no navegador (seção 4.4). */

import { store } from './util.js';

/* As seis camadas são do produto, não do exemplo. */
export const PH = [
 {n:0, short:'Inventário', name:'Inventário e ingestão', q:'O que existe aqui?', tab:'Inventário'},
 {n:1, short:'Capacidades', name:'Mapa macro de capacidades', q:'O que o sistema faz para o negócio?', tab:'Capacidades'},
 {n:2, short:'Componentes', name:'Componentes e estrutura', q:'Quais peças implementam cada capacidade?', tab:'Componentes'},
 {n:3, short:'Fluxos', name:'Fluxos e dados', q:'Por onde passam os dados, e em que ordem?', tab:'Fluxos e dados'},
 {n:4, short:'Regras', name:'Regras de negócio', q:'Quais regras estão enterradas no código?', tab:'Regras'},
 {n:5, short:'Roadmap', name:'Roadmap Strangler Fig', q:'O que modernizar primeiro, e como conviver?', tab:'Roadmap'}
];

/* Quem está logado, vindo da página (decisão 3). */
const lido = (()=>{ try{ return JSON.parse(document.getElementById('sf-usuario').textContent); }catch(e){ return {}; } })();
export const EU = {
  id: lido.id || 'local',
  nome: lido.nome || 'Pessoa local',
  cargo: lido.cargo || 'sem login'
};
export const primeiroNome = nome => String(nome).split(' ')[0];
export const iniciais = nome => { const p=String(nome).trim().split(/\s+/); return ((p[0]||'')[0]||'').concat(p.length>1?p[p.length-1][0]:'').toUpperCase(); };

export const S = {};

function fresh(){
  return {started:false, live:-1, view:-1, approved:{}, ver:{}, diff:{}, gateMode:'wait', running:false,
    rules:{}, edits:{}, editBy:{}, insights:[], insState:{}, unk:[], especialista:[], audit:[], log:[], tabs:[], active:null, speed:+(store('speed')||1),
    kpi:{mapped:0, rules:0, approved:0}, finished:false, btab:'ins', newIns:0, modB:false, shown:{}, mode:{},
    /* vindos do servidor */
    exec:null, visto:0, versoes:{}, auditaveis:[], hashes:[], ajustando:null, regerando:null, dentro:null, retomando:false, enviando:false};
}
export function zerar(){ for(const k of Object.keys(S)) delete S[k]; Object.assign(S, fresh()); }
zerar();
