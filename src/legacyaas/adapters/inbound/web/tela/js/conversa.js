/* A coluna do agente. No croqui, o roteiro rodava aqui; agora cada fala,
   pensamento e ferramenta chega como evento e só é desenhada. O que a tela anima
   sozinha (contagem da ferramenta, "Pensando…") termina quando chega o próximo
   evento, ou na hora, quando a tela está só relendo o que já aconteceu. */

import { ic, esc, $, fmt, marcacao } from './util.js';
import { S } from './estado.js';

const stream = () => $('#stream');
export function push(html, cls, camada){
  const d=document.createElement('div'); d.className='msg '+(cls||'agent'); d.innerHTML=html;
  if(camada!=null) d.dataset.camada=camada;
  stream().appendChild(d); stream().scrollTop=stream().scrollHeight; return d;
}
/* Uma tentativa nova da camada apaga o que a anterior tinha dito (spec, seção 4.2). */
export function apagarCamada(n){ stream().querySelectorAll(`[data-camada="${n}"]`).forEach(d=>d.remove()); toolBox=null; }

export const cite = (f,a,b,r) => `<button class="cite" data-open="${esc(f)}:${a||''}:${b||''}:${r||''}">${esc(f.replace(/\.(cbl|jcl|cpy)$/,''))}${a?':'+a:''}</button>`;

/* Texto com marcadores {{c1}} (citação de código) e {{s1}} (segredo mascarado). */
export function fala(c){
  const refs = c.refs || {};
  const marcador = h => h.replace(/\{\{(\w+)\}\}/g, (m,k)=>{
    const r = refs[k]; if(!r) return '';
    if(r.tipo==='segredo') return `<span class="secret">${ic('lock')} ${esc(r.rotulo)}</span>`;
    return cite(r.arquivo, r.de, r.ate, r.regra);
  });
  if(c.destaque){
    const d = c.destaque, cls = {bom:'good', perigo:'danger'}[d.estilo] || d.estilo;
    const corpo = marcacao(c.texto, marcador).replace(/^<p>|<\/p>$/g,'');
    return `<div class="callout ${cls}"><span class="h">${ic(d.icone)} ${esc(d.titulo)}</span><span>${corpo}</span></div>`;
  }
  return marcacao(c.texto, marcador);
}

/* ---------- o que fica em andamento até o próximo evento ---------- */
let pendente = null;
export function concluirPendente(){
  if(!pendente) return;
  const p = pendente; pendente = null;
  clearTimeout(p.timer);
  if(p.tipo==='pensou') $('summary', p.el).innerHTML = `${ic('idea')} Pensou por ${p.segundos}s ›`;
  else {
    $('.st', p.el).innerHTML = '<span class="ok-dot"></span>';
    const c = p.conteudo, rs = $('.rs', p.el);
    rs.textContent = c.resultado || (c.contagem ? `${fmt(c.contagem.total)}/${fmt(c.contagem.total)} ${c.contagem.unidade||''}` : rs.textContent);
  }
}

export function pensou(c, aoVivo, camada){
  const d = push(`<details class="think"><summary>${ic('idea')} Pensando…</summary><div>${esc(c.texto)}</div></details>`, 'agent', camada);
  pendente = {tipo:'pensou', el:d, segundos:c.segundos};
  if(!aoVivo) concluirPendente();
}

let toolBox=null;
export function endTools(){ toolBox=null; }
export function ferramenta(c, aoVivo, camada){
  if(!toolBox) toolBox = push('<div class="tools"></div>', 'agent', camada);
  const box=$('.tools', toolBox);
  const row=document.createElement('div'); row.className='tool';
  row.innerHTML=`<span class="st"><span class="spin"></span></span><span class="nm">${esc(c.nome)}</span><span class="ar">${esc(c.argumento)}</span><span class="rs"></span>`;
  box.appendChild(row); stream().scrollTop=stream().scrollHeight;
  pendente = {tipo:'ferramenta', el:row, conteudo:c};
  if(!aoVivo){ concluirPendente(); return; }
  /* A contagem anda no ritmo da pausa que o servidor vai esperar. */
  if(c.contagem){
    const passos=12, ms=(c.pausa_ms||1000)/(S.exec?S.exec.velocidade:1)/passos, rs=$('.rs',row), p=pendente; let i=0;
    const anda = () => { i++; rs.textContent = `${fmt(Math.round(c.contagem.total*i/passos))}/${fmt(c.contagem.total)} ${c.contagem.unidade||''}`; if(i<passos) p.timer=setTimeout(anda, ms); };
    anda();
  }
}
