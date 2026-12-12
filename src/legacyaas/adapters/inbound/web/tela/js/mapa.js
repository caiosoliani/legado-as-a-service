/* Mapa com zoom semântico, movido do croqui. Um mundo só, com mapas dentro de
   mapas: capacidades (camada 1), componentes (2), regras (4) e código. As posições
   vêm como dica de layout no conteúdo das camadas; o desenho não conhece o exemplo. */

import { I, esc, $, BUSY, toast } from './util.js';
import { DRAW } from './desenho.js';
import { S } from './estado.js';
import { D as DADOS, ruleById, conteudo, componenteNaVersao } from './dados.js';

const DOM = {rel:'var(--d-rel)', trn:'var(--d-trn)', pre:'var(--d-pre)', reg:'var(--d-reg)', trb:'var(--d-trb)'};
export { DOM };

/* ================= mapa com zoom semântico =================
   Um mundo só, com mapas dentro de mapas. A câmera mergulha e cada peça "abre" quando ocupa a tela.
   Níveis: 1 capacidades · 2 componentes · 3 regras · 4 código. A profundidade liberada depende das camadas aprovadas. */
export const MAP = (()=>{
  const D=DRAW, iso=D.iso, CELL=190, S1=84;
  const LV=['Capacidades','Componentes','Regras','Código'];
  const GX=2*CELL+20+38, GY=2*CELL+20+88+32;
  /* Onde fica cada domínio no piso: dica de layout da camada 1. */
  const org = () => Object.fromEntries(Object.entries(DADOS.DOMAINS).map(([d,o])=>[d,[o.coluna*GX,o.linha*GY]]));
  const SIDE=3*CELL+20, K2=S1*1.5/SIDE, SW=900, SH=600, K3=S1*1.73/SW;
  let host, svg, root, W=800, H=500, cam=null, ents={}, focus='root', sel=null, key='', anim=0, target='root', caps=[], painted={};

  const depth = () => S.shown[4]?4:S.shown[2]?2:1;
  const ver1 = () => S.diff[1]==='v1'&&S.view===1?1:S.ver[1];
  /* A capacidade onde a peça aparece no mapa: a dela ou, se ela não está nesta versão, a que a contém. */
  const homeCap = id => { const c=DADOS.CMPN[id].cap; if(caps.includes(c)) return c; return caps.find(k=>DADOS.IN[k]&&DADOS.IN[k].n.some(p=>p[0]===id))||c; };
  const short = id => id.length>12&&id.includes('_')?[id.slice(0,id.lastIndexOf('_')+1),id.slice(id.lastIndexOf('_')+1)]:[id];
  const icon = (k,x,y,s) => `<g class="ico" transform="translate(${D.f(x-12*s)} ${D.f(y-12*s)}) scale(${s})">${I[k]}</g>`;
  const wrap = (t,n) => { const o=['']; t.split(' ').forEach(w=>{ const l=o[o.length-1]; if((l+' '+w).length>n) o.push(w); else o[o.length-1]=l?l+' '+w:w; }); return o; };
  const cross = (cx,cy) => `<path class="ol" stroke-width="5" opacity=".75" d="M${cx-46} ${cy-32}Q${cx} ${cy-6} ${cx+46} ${cy+28}M${cx+44} ${cy-34}Q${cx+4} ${cy} ${cx-44} ${cy+30}"/>`;

  function build(fresh){
    D.reseed(77); ents={}; caps=(conteudo(1,ver1())||{capacidades:[]}).capacidades.map(k=>k.id);
    const ORG=org(), v1=conteudo(1,1), novos=S.diff[1]==='diff'&&!S.approved[1]&&v1?caps.filter(id=>!v1.capacidades.some(k=>k.id===id)):[];
    const at=id=>{ const [d,c,r]=DADOS.POS[id]; return [ORG[d][0]+(c+.5)*CELL+10, ORG[d][1]+(r+.5)*CELL+10]; };
    const c1=S.approved[1]?'col':'', c2=S.approved[2]?'col':'';
    const side=2*CELL+20, strip=88;
    let l1=Object.keys(ORG).map(d=>{ const [x,y]=ORG[d], p=iso(x+(DADOS.DOMAINS[d].rotulo_x||16),y+side+strip-14); return `<g class="sl ${c1}" style="--c:${DOM[d]}">${D.slab(x,y,side,side+strip,18)}<text transform="matrix(${D.C},${D.N},${-D.C},${D.N},${D.f(p[0])},${D.f(p[1])})" font-size="29" font-weight="700">${esc(DADOS.DOMAINS[d].rotulo||DADOS.GRP_NAMES[d])}</text></g>`; }).join('');
    l1 += DADOS.E1.filter(e=>caps.includes(e[0])&&caps.includes(e[1])).map(([a,b,c])=>D.link(at(a),at(b),62,c).s).join('');
    const order=caps.slice().sort((a,b)=>at(a)[0]+at(a)[1]-at(b)[0]-at(b)[1]);
    let over='';
    order.forEach((id,i)=>{
      const c=DADOS.CAP[id],[x,y]=at(id),[cx,cy]=iso(x,y), h=22+parseInt(c.loc)*.37, nw=novos.includes(id);
      const t=D.tag(cx,cy+S1/2+5,nw?[...DADOS.NM[id],'(novo)']:DADOS.NM[id],22);
      l1+=`<g data-m="${id}" tabindex="0" role="button" aria-label="${esc(c.label)}"><g class="${fresh?'drop-in':''}" style="animation-delay:${i*70}ms"><g class="lift"><g class="bk ${c1}" style="--c:${c.dead?'var(--faint)':DOM[c.d]};--dl:${i*110}ms">${D.box(x,y,S1,h)}${c.dead?cross(cx,cy-h):icon('cap',cx,cy-h,1.5)}</g></g>${t.s}</g></g>`;
      if(c.hot==='danger') over+=D.loop(cx,cy-h/2,90,54+h*.3)+`<text class="redt hal" x="${D.f(cx+(id==='EXT'?10:-t.w/2-8))}" y="${D.f(id==='EXT'?cy-h-72:cy+78)}" text-anchor="${id==='EXT'?'middle':'end'}" font-size="23">${id==='EXT'?'recalcula tarifa':'autor único'}</text>`;
      ents[id]={id,lv:2,x:cx,y:cy,bw:SIDE*1.73*K2*1.2,bh:(SIDE+120)*K2*1.18,open:!!DADOS.IN[id],col:DOM[c.d]};
    });
    let l2='';
    order.filter(id=>DADOS.IN[id]).forEach(id=>{
      const G=DADOS.IN[id], o=ents[id], p=(c,r)=>[(c-1)*CELL,(r-1)*CELL], pos={}; G.n.forEach(([n,c,r])=>pos[n]=p(c,r));
      let s=`<g class="sl ${c2}" style="--c:${DADOS.CAP[id].dead?'var(--faint)':o.col}">${D.slab(-SIDE/2,-SIDE/2,SIDE,SIDE,20)}</g>`, lb='', bl='', l3='';
      const ln=(a,b,cut,t,c)=>{ const l=D.link(a,b,cut,c); s+=l.s; if(t) lb+=`<text class="mo hal ${c==='danger'?'redt':''}" x="${D.f(l.m[0])}" y="${D.f(l.m[1]-11)}" text-anchor="middle" font-size="16">${esc(t)}</text>`; };
      G.e.forEach(([a,b,t,c])=>ln(pos[a],pos[b],60,t,c));
      G.d.forEach(([to,c,r,me,dir,t,cls])=>{
        const q=p(c,r), dd=dir==='out'; ln(dd?pos[me]:q, dd?q:pos[me], dd?[60,48]:[48,60], t, cls);
        const [cx,cy]=iso(...q), tg=D.tag(cx,cy-24,[...short(to),'em '+DADOS.NM[homeCap(to)].join(' ')],19);
        lb+=`<g class="door ${cls||''}" data-m="${to}" tabindex="0" role="button" aria-label="Ir para ${esc(to)}">${tg.s}</g>`;
      });
      G.n.slice().sort((a,b)=>a[1]+a[2]-b[1]-b[2]).forEach(([n,,],i)=>{
        const c=DADOS.CMPN[n],[x,y]=pos[n],[cx,cy]=iso(x,y), h={prog:44,table:38,job:26,tx:18,copy:12}[c.kind], kk=componenteNaVersao(n), dead=!!(kk&&kk.morto);
        const shape=c.kind==='table'?D.cyl(x,y,S1*.9,h):c.kind==='copy'?D.box(x,y,S1,h)+D.box(x-4,y-4,S1-6,h-2,{z:h+4}):D.box(x,y,S1,h), top=c.kind==='copy'?2*h+2:h;
        const t=D.tag(cx,cy+S1/2+5,short(n),20,{mono:1});
        bl+=`<g data-m="${n}" tabindex="0" role="button" aria-label="${esc(c.label)}"><g class="lift"><g class="bk ${c2}" style="--c:${dead?'var(--faint)':DOM[c.d]};--dl:${i*150}ms">${shape}${dead&&c.kind==='prog'?cross(cx,cy-top):icon(c.kind,cx,cy-top,1.45)}</g></g>${t.s}</g>`;
        if(c.hot==='danger'&&c.kind==='prog') lb+=D.loop(cx,cy-h/2,90,74);
        if(c.rules&&c.rules.every(ruleById)){
          const ex=o.x+cx*K2, ey=o.y+(cy-h/2)*K2, rs=c.rules.map(ruleById), n2=rs.length;
          ents[n]={id:n,lv:3,up:id,x:ex,y:ey,bw:SW*K3*K2,bh:(SH+30)*K3*K2,open:true};
          let sh=`<g class="chrome"><path class="rcard pg" fill="var(--panel-2)" stroke="var(--ink)" stroke-width="3" d="${D.wob([[-450,-300],[450,-300],[450,300],[-450,300]],4)}"/><text class="mo" x="-420" y="-252" font-size="30" font-weight="700">${n}</text><text x="420" y="-254" font-size="21" text-anchor="end">${n2} regra${n2>1?'s':''}</text></g>`;
          rs.forEach((r,k)=>{
            const rx=n2===1?0:k%2?216:-216, ry=n2>2?(k<2?-100:162):28, done=S.rules[r.id]==='ok'||S.rules[r.id]==='adj';
            ents[r.id]={id:r.id,lv:4,up:n,x:ex+rx*K3*K2,y:ey+ry*K3*K2,bw:430*K3*K2,bh:256*K3*K2,open:true};
            const tx=wrap(S.edits[r.id]||r.txt,40).slice(0,6), src=DADOS.CODE[r.f], code=src.src.split('\n').slice(r.a-src.start,r.b-src.start+1), lh=Math.min(13,184/code.length);
            const st=done?'aprovada':r.dead?'código morto':r.review?'precisa de revisão':'pendente';
            sh+=`<g class="rcard ${done?'ok':''}" data-m="${r.id}" tabindex="0" role="button" aria-label="Regra ${r.id}" style="--c:${DOM[c.d]}" transform="translate(${rx} ${ry})"><path class="pg" d="${D.wob([[-206,-120],[206,-120],[206,120],[-206,120]],2.5)}"/>
             <text class="mo" x="-190" y="-91" font-size="21" font-weight="700">${r.id}</text><text x="190" y="-92" font-size="15" text-anchor="end" class="${r.review&&!done?'redt':''}">${done?'✓ ':''}${st}</text>
             <g data-txt="${r.id}">${tx.map((l,i)=>`<text x="-190" y="${-58+i*24}" font-size="18">${esc(l)}</text>`).join('')}<text class="mo" x="-190" y="104" font-size="14">${r.f.replace('.cbl','')}:${r.a}–${r.b}</text><text x="190" y="104" font-size="15" text-anchor="end">${S.edits[r.id]?'validada por humano':'confiança '+r.conf.toFixed(2).replace('.',',')}</text></g>
             <g data-code="${r.id}" display="none">${code.map((l,i)=>`<text class="mo" xml:space="preserve" style="white-space:pre" x="-190" y="${D.f(-66+i*lh)}" font-size="${D.f(Math.min(9.6,lh*.8))}"><tspan opacity=".55">${String(r.a+i).padStart(4)}  </tspan>${esc(l.slice(6))}</text>`).join('')}</g></g>`;
            if(r.conflict) sh+=`<g data-hot="${r.id}">${D.loop(rx-141,ry-97,66,23)}</g>`;
          });
          const cf=rs.find(r=>r.conflict);
          if(cf){ const other=cf.other, t2=D.tag(0,-290,[`${cf.id} conflita com ${other} em ${ruleById(other).f.replace('.cbl','')} →`],18); sh+=`<g class="door danger chrome" data-m="${other}" tabindex="0" role="button" aria-label="Ir para ${other}">${t2.s}</g>`; }
          l3+=`<g data-in="${n}" display="none" transform="translate(${D.f(cx)} ${D.f(cy-h/2)}) scale(${K3})">${sh}</g>`;
        }
      });
      l2+=`<g data-in="${id}" display="none" transform="translate(${D.f(o.x)} ${D.f(o.y)}) scale(${K2})"><g data-body="${id}">${s}${bl}${lb}</g>${l3}</g>`;
    });
    const mx=GX+side, my=GY+side+strip;
    ents.root={id:'root',lv:1,x:(mx-my)*D.C/2,y:(mx+my)*.25-20,bw:(mx+my)*D.C+20,bh:(mx+my)*.5+130,open:true};
    root.innerHTML=`<g data-body="root">${l1}${over}</g>${l2}`;
  }

  /* câmera */
  /* margens livres por nível, para a folha não passar por baixo dos controles [esq, dir, topo, base] */
  const pad = e => W<560?[8,8,44,150]:[[0,0,0,0],[14,14,34,24],[16,128,46,62],[16,128,46,128]][e.lv-1];
  const fitW = e => { const p=pad(e); return Math.max(e.bw/(W-p[0]-p[1]), e.bh/Math.max(120,H-p[2]-p[3]))*W*1.02; };
  const view = e => { const w=fitW(e), p=pad(e); return {x:e.x+(p[1]-p[0])/2/W*w, y:e.y+(p[3]-p[2])/2/W*w, w}; };
  const ease = (r,a,b) => { const t=Math.max(0,Math.min(1,(r-a)/(b-a))); return t*t*(3-2*t); };
  const opened = e => e.lv===1?1:(e.lv===2?depth()>=2:depth()>=4)?(e.lv===4?ease(fitW(e)/cam.w,.66,.9):ease(fitW(e)/cam.w,.34,.66)):0;
  const inView = (e,m) => Math.abs(e.x-cam.x)<cam.w/2*m+e.bw/2 && Math.abs(e.y-cam.y)<cam.w*H/W/2*m+e.bh/2;
  const minW = () => { const d=depth(), v=Object.values(ents).find(e=>e.lv===(d===1?2:d===2?3:4)&&e.open); return d===4?fitW(v)*.8:fitW(v)/.33; };
  function show(g,o){ if(!g) return; if(o<=.01) g.setAttribute('display','none'); else { g.removeAttribute('display'); g.style.opacity=o>.99?'':o.toFixed(3); } }
  function frame(){
    if(!cam||!host.isConnected) return;
    const z=W/cam.w; root.setAttribute('transform',`translate(${W/2} ${H/2}) scale(${z}) translate(${-cam.x} ${-cam.y})`);
    const hide={}, near={}; let deep=ents.root;
    Object.values(ents).forEach(e=>{ if(!e.open||e.lv===1||e.lv===4) return; e.d=Math.hypot(e.x-cam.x,e.y-cam.y); if(!near[e.lv]||e.d<near[e.lv].d) near[e.lv]=e; });
    Object.values(ents).forEach(e=>{
      if(e.lv===1||!e.open) return;
      const o=inView(e,1)&&(e.lv===4||near[e.lv]===e)?opened(e):0;
      if(e.lv<4){ show(root.querySelector(`[data-in="${e.id}"]`),o); const up=e.up||'root'; if(inView(e,.5)) hide[up]=Math.max(hide[up]||0,o); }
      else { show(root.querySelector(`[data-txt="${e.id}"]`),1-o); show(root.querySelector(`[data-code="${e.id}"]`),o); }
      if(o>.5&&Math.abs(e.x-cam.x)<e.bw*.5&&Math.abs(e.y-cam.y)<e.bh*.5&&e.lv>deep.lv) deep=e;
    });
    root.querySelectorAll('[data-body]').forEach(b=>show(b,1-(hide[b.dataset.body]||0)));
    if(deep.id!==focus){ focus=deep.id; if(sel&&DADOS.CMPN[sel]&&homeCap(sel)!==focus) sel=null; hud(); }
  }
  /* interpolação de zoom suave (van Wijk e Nuij, 2003): afasta, viaja e mergulha */
  function fly(id,fast){
    const e=ents[id]||ents.root; target=e.id; cancelAnimationFrame(anim);
    const a={...cam}, b=view(e);
    if(fast||!cam||!host.isConnected||!host.clientWidth||matchMedia('(prefers-reduced-motion: reduce)').matches){ cam=b; frame(); return; }
    const rho=1.3, dx=b.x-a.x, dy=b.y-a.y, d2=dx*dx+dy*dy, d1=Math.sqrt(d2); let len, at;
    if(d1<b.w*1e-4){ len=Math.abs(Math.log(b.w/a.w))/rho; at=t=>({x:a.x+dx*t,y:a.y+dy*t,w:a.w*Math.pow(b.w/a.w,t)}); }
    else { const r2=rho*rho, b0=(b.w*b.w-a.w*a.w+r2*r2*d2)/(2*a.w*r2*d1), b1=(b.w*b.w-a.w*a.w-r2*r2*d2)/(2*b.w*r2*d1), r0=-Math.asinh(b0), r1=-Math.asinh(b1); len=(r1-r0)/rho;
      at=t=>{ const s=t*len, u=a.w/(r2*d1)*(Math.cosh(r0)*Math.tanh(rho*s+r0)-Math.sinh(r0)); return {x:a.x+u*dx,y:a.y+u*dy,w:a.w*Math.cosh(r0)/Math.cosh(rho*s+r0)}; }; }
    const dur=Math.max(450,Math.min(2400,Math.abs(len)*520)), t0=performance.now();
    const step=now=>{ const t=Math.min(1,Math.max(0,(now-t0)/dur)), k=t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2; cam=t<1?at(k):b; frame(); if(t<1) anim=requestAnimationFrame(step); };
    anim=requestAnimationFrame(step);
  }
  function zoomAt(k,px,py){
    cancelAnimationFrame(anim); target=null;
    const w=Math.min(fitW(ents.root)*1.15,cam.w*k), lim=minW(), nw=Math.max(lim,w);
    if(w<lim&&depth()<4) lockHint();
    const fx=(px/W-.5), fy=(py-H/2)/W; cam={x:cam.x+fx*(cam.w-nw),y:cam.y+fy*(cam.w-nw),w:nw}; frame();
  }
  let hintT=0;
  function lockHint(){ if(Date.now()-hintT<5000) return; hintT=Date.now(); toast(depth()===1?'O interior das peças é mapeado na camada 2, depois que você aprovar a 1.':'As regras dentro dos programas são extraídas na camada 4.'); }
  function go(id){
    const e=ents[id];
    if(id==='root'||(e&&e.open&&(e.lv===2?depth()>=2:depth()>=4))){ sel=null; fly(id); hud(); return; }
    if(DADOS.CMPN[id]){ const c=homeCap(id); if(focus!==c&&depth()>=2) fly(c); focus=c; sel=id; hud(); return; }
    sel=id; hud();
    if(DADOS.CAP[id]&&DADOS.IN[id]) lockHint();
  }
  const up = () => { if(sel){ sel=null; hud(); return; } go(ents[focus].up||'root'); };
  function pathOf(id){ const o=[]; for(let e=ents[id];e&&e.id!=='root';e=ents[e.up]) o.unshift(e.id); return ['root',...o]; }
  const label = id => id==='root'?(DADOS.fonte?DADOS.fonte.nome:''):DADOS.CAP[id]?DADOS.NM[id].join(' '):id;

  /* texto sobre o mapa */
  function hud(){
    root.querySelectorAll('.sel').forEach(g=>g.classList.remove('sel'));
    if(sel) root.querySelectorAll(`g[data-m="${sel}"]:not(.door)`).forEach(g=>g.classList.add('sel'));
    const lv=ents[focus].lv, dp=depth();
    root.querySelectorAll('.rcard[data-m]').forEach(g=>{ const off=lv===4&&g.dataset.m!==focus; g.style.opacity=off?0:1; g.style.pointerEvents=off?'none':''; }); root.querySelectorAll('.chrome').forEach(g=>{ g.style.opacity=lv===4?0:1; g.style.pointerEvents=lv===4?'none':''; }); root.querySelectorAll('[data-hot]').forEach(g=>g.style.opacity=lv===4&&g.dataset.hot!==focus?0:1);
    $('.crumbz',host).innerHTML=pathOf(focus).map(i=>`<button data-m="${i}">${esc(label(i))}</button>`).join('<span>›</span>');
    $('.ladder',host).innerHTML=LV.map((n,i)=>{ const lk=i+1>dp; return `<button data-lv="${i+1}" class="${i+1===lv?'on':''} ${lk?'lk':''}" title="${lk?'Ainda não mapeado':'Ir para este nível'}"><span>${n}</span><i></i></button>`; }).join('');
    host.dataset.lv=lv; $('.up',host).hidden=focus==='root'&&!sel;
    const id=sel||focus, files=a=>(a||[]).length?`<div class="flist">${a.map(x=>`<button class="cite" data-open="${x}">${x}</button>`).join('')}</div>`:'';
    let h='';
    if(id==='root') h=`<h3>${S.approved[1]?'O sistema inteiro':'O sistema inteiro, em hipótese'}</h3><p>${S.approved[1]?'':'Só em traço porque ainda é hipótese. As peças são preenchidas quando você aprovar. '}${dp>1?'Clique em uma peça ou role o mouse para entrar nela.':'Clique em uma peça para ver a evidência.'}</p>`;
    else if(DADOS.CAP[id]){ const c=DADOS.CAP[id]; h=`<h3>${esc(c.label)}</h3><p>${esc(c.desc)}</p>${c.hotTxt?`<p class="al">${esc(c.hotTxt)}</p>`:''}<p class="note">${c.prog} programas, ${c.loc} linhas, risco ${c.risk} de 5${DADOS.IN[id]?'':'. Interior fora das 4 capacidades priorizadas.'}</p>${files(c.files)}`; }
    else if(DADOS.CMPN[id]){ const c=DADOS.CMPN[id]; h=`<h3>${esc(c.label)}</h3><p>${esc(c.sub)}</p>${c.hotTxt?`<p class="al">${esc(c.hotTxt)}</p>`:''}${c.rules&&dp<4?`<p class="note">As regras deste programa aparecem na camada 4.</p>`:''}${files(c.files)}`; }
    else { const r=ruleById(id), dn=S.rules[id]==='ok'||S.rules[id]==='adj'; h=`<h3>${r.id}</h3><p>${esc(S.edits[id]||r.txt)}</p><div class="flist"><button class="cite" data-open="${r.f}:${r.a}:${r.b}:${r.id}">abrir ${r.f}</button></div>${dn||r.dead||S.approved[4]?'':`<div class="flist">${r.review?'':`<button class="btn sm good" data-approve="${id}">Aprovar</button>`}<button class="btn sm" data-edit="${id}">${r.review?'Revisar':'Editar'}</button></div>`}`; }
    $('.mcap',host).innerHTML=h;
  }
  function init(){
    host=document.createElement('div'); host.className='map';
    host.innerHTML=`<svg aria-label="Mapa do sistema com zoom"><g></g></svg><div class="working" hidden></div><div class="crumbz"></div><div class="ladder"></div><div class="mkey"><span>só traço: hipótese da IA<i></i></span><span>preenchido: aprovado por você<i style="background:var(--grain),var(--d-pre)"></i></span><span>altura: linhas de código</span></div><div class="mcap"></div><div class="mzoom"><button class="btn up" data-mz="up">Subir um nível</button><button class="btn" data-mz="out" aria-label="Afastar">−</button><button class="btn" data-mz="in" aria-label="Aproximar">+</button></div>`;
    svg=$('svg',host); root=$('g',svg);
    const ro=new ResizeObserver(()=>{ if(!host.clientWidth||!host.clientHeight) return; W=host.clientWidth; H=host.clientHeight; if(!ents.root) return; if(target) fly(target,1); else frame(); }); ro.observe(host);
    svg.addEventListener('wheel',e=>{ e.preventDefault(); const b=svg.getBoundingClientRect(); zoomAt(Math.exp(Math.max(-120,Math.min(120,e.deltaY*(e.deltaMode?30:1)))*.0024),e.clientX-b.left,e.clientY-b.top); },{passive:false});
    let dn=null, moved=false;
    svg.addEventListener('pointerdown',e=>{ dn={x:e.clientX,y:e.clientY,c:{...cam}}; moved=false; });
    svg.addEventListener('pointermove',e=>{ if(!dn) return; const dx=e.clientX-dn.x, dy=e.clientY-dn.y; if(!moved&&Math.hypot(dx,dy)<5) return; if(!moved){ moved=true; cancelAnimationFrame(anim); target=null; dn.c={...cam}; svg.setPointerCapture(e.pointerId); svg.classList.add('drag'); } cam={...cam,x:dn.c.x-dx*cam.w/W,y:dn.c.y-dy*cam.w/W}; frame(); });
    const end=()=>{ dn=null; svg.classList.remove('drag'); }; svg.addEventListener('pointerup',end); svg.addEventListener('pointercancel',end);
    host.addEventListener('click',e=>{
      const t=e.target.closest('[data-m],[data-mz],[data-lv]'); if(!t||(moved&&svg.contains(t))){ moved=false; return; }
      if(t.dataset.m) go(t.dataset.m);
      else if(t.dataset.mz) t.dataset.mz==='up'?up():zoomAt(t.dataset.mz==='in'?.6:1.6,W/2,H/2);
      else { const n=+t.dataset.lv; if(n>depth()){ hintT=0; lockHint(); return; } const p=pathOf(focus), full=DADOS.TRILHA; go(p[n-1]||(p.length===1?full[n-1]:Object.values(ents).find(x=>x.lv===n&&x.open&&pathOf(x.id).includes(focus))?.id)||full[n-1]); }
    });
    svg.addEventListener('keydown',e=>{ const t=e.target.closest('[data-m]'); if(t&&(e.key==='Enter'||e.key===' ')){ e.preventDefault(); e.stopPropagation(); go(t.dataset.m); } });
  }
  return {
    up, go, homeCap:id=>homeCap(id), visible:()=>host&&host.isConnected&&host.offsetParent!==null,
    reset(){ key=''; cam=null; focus='root'; sel=null; target='root'; ents={}; cancelAnimationFrame(anim); if(host) host.remove(); },
    /* coloca o mapa no painel da camada e, se pedido, leva a câmera até o ponto da história */
    mount(slot,o){
      o=o||{}; if(!host) init(); if(host.parentNode!==slot) slot.appendChild(host);
      if(host.clientWidth){ W=host.clientWidth; H=host.clientHeight; }
      const k=[ver1(),!!S.approved[1]&&S.diff[1]==='diff'&&S.live>1,S.ver[2],S.diff[1],JSON.stringify(S.rules),JSON.stringify(S.edits)].join('|');
      if(k!==key||o.fresh){ key=k; build(o.fresh); if(!ents[focus]) focus='root'; if(target&&!ents[target]) target='root'; }
      if(!o.fresh) root.querySelectorAll('.drop-in').forEach(g=>g.classList.remove('drop-in'));
      if(!cam) fly('root',1);
      requestAnimationFrame(()=>root.querySelectorAll('.bk,.sl').forEach(g=>{ const inner=g.closest('[data-in]'); g.classList.toggle('col',!!S.approved[inner?2:1]); }));
      svg.classList.toggle('flows',!!S.shown[3]);
      const w=$('.working',host); w.hidden=!o.working; if(o.working) w.innerHTML=BUSY+esc(o.working);
      if(o.to) { sel=null; fly(o.to); } else frame();
      hud();
    }
  };
})();
