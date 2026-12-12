/* Ponto de entrada da tela: tema, cliques, teclado e abertura da jornada. */

import { $, $$, store, toast } from './util.js';
import { S, PH } from './estado.js';
import { D } from './dados.js';
import { MAP } from './mapa.js';
import { renderPhase } from './camadas.js';
import * as P from './paineis.js';
import * as J from './jornada.js';

document.addEventListener('click', e=>{
  const t = e.target.closest('[data-step],[data-tab],[data-close],[data-open],[data-approve-phase],[data-adjust],[data-regen],[data-regenok],[data-adjfill],[data-adjsend],[data-adjcancel],[data-ver],[data-diff],[data-mode],[data-keep],[data-drop],[data-approve],[data-edit],[data-save],[data-cancel],[data-fill],[data-bulk],[data-modb],[data-goto],[data-file],[data-b],[data-pi],[data-ask]');
  if(!t) return;
  const d=t.dataset;
  if(d.close){ e.stopPropagation(); S.tabs=S.tabs.filter(x=>x.id!==d.close); const p=P.paneEl(d.close); p.remove(); if(S.active===d.close) S.active = S.tabs.length?S.tabs[S.tabs.length-1].id:null; if(S.active&&S.active.startsWith('phase:')) S.view=+S.active.split(':')[1]; P.renderTabs(); P.renderTree(); return; }
  if(d.step!==undefined){ const n=+d.step; if(S.approved[n]||n===S.live){ P.openTab('phase:'+n, PH[n].tab,'phase',false); renderPhase(n,{zoom:true}); } else toast(`A camada ${n} abre quando a camada ${n-1} for aprovada.`); return; }
  if(d.tab){ S.active=d.tab; if(d.tab.startsWith('phase:')) S.view=+d.tab.split(':')[1]; P.renderTabs(); P.renderTree(); return; }
  if(d.open!==undefined){ const [f,a,b,r]=d.open.split(':'); P.openCode(f, a?+a:0, b?+b:(a?+a:0), r||null); return; }
  if(d.file){ P.openCode(d.file); return; }
  if(d.approvePhase!==undefined){ J.aprovarCamada(+d.approvePhase); return; }
  if(d.adjust){ S.gateMode='adjust'; P.showGate(S.live); setTimeout(()=>$('#adjTxt')&&$('#adjTxt').focus(),30); return; }
  if(d.regen){ S.gateMode='regen'; P.showGate(S.live); return; }
  if(d.regenok){ J.gerarDeNovo(S.live); return; }
  if(d.adjfill!==undefined){ $('#adjTxt').value = D.GATE[S.live].adj[+d.adjfill]; $('#adjTxt').focus(); return; }
  if(d.adjsend){ const v=$('#adjTxt').value.trim() || D.GATE[S.live].adj[0]; J.ajustar(S.live, v); return; }
  if(d.adjcancel){ S.gateMode='wait'; P.showGate(S.live); return; }
  if(d.ver){ const [n,v]=d.ver.split(':').map(Number); S.diff[n]= v===1?'v1':null; renderPhase(n,{}); return; }
  if(d.diff!==undefined){ const n=+d.diff; S.diff[n] = S.diff[n]==='diff'?null:'diff'; renderPhase(n,{}); return; }
  if(d.mode){ const [n,m]=d.mode.split(':'); S.mode[n]=m; renderPhase(+n,{}); P.guardarPreferencias(); return; }
  if(d.keep){ J.decidirSugestao(d.keep, true); return; }
  if(d.drop){ J.decidirSugestao(d.drop, false); return; }
  if(d.approve){ J.aprovarRegra(d.approve); return; }
  if(d.edit){ S.mode[4]='tab'; P.openTab('phase:4',PH[4].tab,'phase',false); renderPhase(4,{}); const box=$('#edit-'+d.edit); if(box){ box.hidden=false; $('#row-'+d.edit).scrollIntoView({block:'center'}); $('#ta-'+d.edit).focus(); } return; }
  if(d.cancel){ $('#edit-'+d.cancel).hidden=true; return; }
  if(d.fill){ const s=(D.CORRECOES||{})[d.fill]; if(s) $('#ta-'+d.fill).value = s.texto; return; }
  if(d.save){ const v=$('#ta-'+d.save).value.trim(); if(v) J.corrigirRegra(d.save, v); return; }
  if(d.bulk){ J.aprovarEmLote(); return; }
  if(d.modb){ J.gerarConvivencia(); return; }
  if(d.goto){ const n=+d.goto.slice(1); P.openTab('phase:'+n,PH[n].tab,'phase',false); renderPhase(n,{zoom:true}); return; }
  if(d.b){ const bt=$('#bottom'), same=S.btab===d.b&&!bt.classList.contains('closed'); bt.classList.toggle('closed',same); S.btab=d.b; P.renderBottom(); P.guardarPreferencias(); return; }
  if(d.pi!==undefined){ P.palPick(+d.pi); return; }
  if(d.ask){ J.perguntarEspecialista(d.ask); return; }
});

$('#tabs').addEventListener('keydown', e=>{ if(e.key==='Enter') e.target.click(); });
$('#tree').addEventListener('keydown', e=>{ if(e.key==='Enter'&&e.target.dataset.file) P.openCode(e.target.dataset.file); });
$('#btnTheme').onclick=P.toggleTheme; $('#btnPresent').onclick=P.togglePresent; $('#btnReset').onclick=J.reiniciar; $('#btnPalette').onclick=P.openPalette;
$('#paletteBg').addEventListener('click', e=>{ if(e.target.id==='paletteBg') P.closePalette(); });
$('#palIn').addEventListener('input', P.filterPal);
$('#palIn').addEventListener('keydown', P.palKey);
document.addEventListener('keydown', e=>{
  if((e.ctrlKey||e.metaKey) && e.key.toLowerCase()==='k'){ e.preventDefault(); P.openPalette(); }
  else if((e.ctrlKey||e.metaKey) && e.key==='Enter' && S.started && !S.running){ e.preventDefault(); J.aprovarCamada(S.live); }
  else if(e.key==='Escape'){ if(!$('#paletteBg').hidden) P.closePalette(); else if(MAP.visible()&&!/TEXTAREA|INPUT/.test(e.target.tagName)) MAP.up(); }
});
$('#composer').addEventListener('submit', e=>{
  e.preventDefault();
  const v=$('#ask').value.trim(); if(!v) return; $('#ask').value='';
  if(!S.exec){ toast('Abra um repositório ou o exemplo antes de perguntar.'); return; }
  if(S.gateMode==='adjust' && D.GATE[S.live] && D.GATE[S.live].adj){ J.ajustar(S.live, v); return; }
  J.perguntar(v);
});
$('#ask').addEventListener('keydown', e=>{ if(e.key==='Enter' && !e.shiftKey){ e.preventDefault(); $('#composer').requestSubmit(); } });

const th = store('theme'); if(th) document.documentElement.setAttribute('data-theme', th);
J.abrir();
