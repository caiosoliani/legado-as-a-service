/* Ícones, escape, seletores e formatação. Movidos do croqui sem alteração. */

export const I = {
  cap:'<path d="M3 7l9-4 9 4-9 4z"/><path d="M3 12l9 4 9-4M3 17l9 4 9-4"/>',
  prog:'<path d="M14 3H6v18h12V7z"/><path d="M14 3v4h4M9 13l-2 2 2 2M15 13l2 2-2 2"/>',
  tx:'<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M7 21h10M7 9h6"/>',
  job:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  table:'<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  copy:'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V4H4v12h4"/>',
  flame:'<path d="M12 21c4 0 7-2.7 7-6.5 0-4-3-6-4-9-1 2.5-2.5 3.5-4 3.5C11 6 10 4 9 3c-1 4-4 6.5-4 11.5C5 18.3 8 21 12 21z"/>',
  user:'<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
  check:'<path d="M5 12l5 5L20 7"/>',
  lock:'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  shield:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  alert:'<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/>',
  idea:'<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
  folder:'<path d="M4 5h6l2 2h8v12H4z"/>',
  file:'<path d="M14 3H6v18h12V7z"/><path d="M14 3v4h4"/>',
  zip:'<path d="M14 3H6v18h12V7z"/><path d="M14 3v4h4M11 6h1M11 9h1M11 12h1M10 15h3v3h-3z"/>',
  git:'<circle cx="6" cy="6" r="2"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="9" r="2"/><path d="M6 8v8M18 11c0 4-6 3-11 6"/>',
  eye:'<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  diff:'<path d="M6 3v12M18 9v12M3 6h6M15 18h6M18 3v3"/>',
  dl:'<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
  zin:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M8 11h6M11 8v6"/>',
  zout:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M8 11h6"/>',
  fit:'<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>'
};
export const ic = (n, cls) => `<svg class="i ${cls||''}" viewBox="0 0 24 24" aria-hidden="true">${I[n]}</svg>`;
export const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const $ = (s, r=document) => r.querySelector(s);
export const $$ = (s, r=document) => Array.from(r.querySelectorAll(s));
export const fmt = n => n.toLocaleString('pt-BR');
export const hhmm = d => d.toTimeString().slice(0,5);
export const BUSY = '<span class="spin"></span>';

/* Preferências de tela: ficam no navegador (spec, seção 4.4). */
export function store(k,v){try{ if(v===undefined) return localStorage.getItem('sf-'+k); localStorage.setItem('sf-'+k,v);}catch(e){return null}}

/* Marcação mínima das falas (decisão 7): **negrito**, listas com "- ", parágrafos
   por linha em branco. Tudo é escapado antes; nenhum HTML vem do servidor. */
export function negrito(t){ return esc(t).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>'); }
export function marcacao(texto, marcador){
  marcador = marcador || (x=>x);
  const inline = t => marcador(negrito(t));
  return texto.split(/\n\s*\n/).map(bloco=>{
    let out='', lista=[];
    const fecha = () => { if(lista.length){ out+=`<ul>${lista.map(l=>`<li>${inline(l)}</li>`).join('')}</ul>`; lista=[]; } };
    bloco.split('\n').forEach(l=>{ if(/^- /.test(l)) lista.push(l.slice(2)); else if(l.trim()){ fecha(); out+=`<p>${inline(l)}</p>`; } });
    fecha(); return out;
  }).join('');
}

let toastT;
export function toast(t){ const el=$('#toast'); el.textContent=t; el.hidden=false; clearTimeout(toastT); toastT=setTimeout(()=>el.hidden=true, 4200); }
