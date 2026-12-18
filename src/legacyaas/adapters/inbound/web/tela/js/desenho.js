/* Traço à mão em SVG, sem biblioteca: DRAW, a ilustração da entrada e os anéis
   do stepper. Movidos do croqui sem alteração. */

import { esc } from './util.js';

export const DRAW = (()=>{
  const C=.866, N=.5;
  let seed=11;
  const reseed = s => { seed = s; };
  const rnd = () => (seed = seed*16807%2147483647)/2147483647;
  const j = a => (rnd()-.5)*2*a;
  const iso = (x,y,z) => [(x-y)*C, (x+y)*N-(z||0)];
  const f = n => Math.round(n*10)/10;
  const lerp = (a,b,t) => [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t];
  const dist = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1]);
  /* polígono com arestas levemente tortas */
  const wob = (p,a,open) => { let d=`M${f(p[0][0])} ${f(p[0][1])}`; const n=open?p.length-1:p.length; for(let i=0;i<n;i++){ const u=p[i], v=p[(i+1)%p.length], m=lerp(u,v,.35+rnd()*.3); d+=`Q${f(m[0]+j(a))} ${f(m[1]+j(a))} ${f(v[0])} ${f(v[1])}`; } return d+(open?'':'Z'); };
  /* rabisco em zigue-zague dentro de um quadrilátero A-B / D-C */
  const scrib = (q,gap,slant) => { const [A,B,C2,D]=q, n=Math.max(3,Math.ceil(Math.max(dist(A,B),dist(D,C2))/gap)); const cl=t=>Math.min(.985,Math.max(.015,t)); let d=''; for(let i=0;i<=n;i++){ const t=i/n, p=lerp(A,B,cl(t+(slant||0))), q2=lerp(D,C2,cl(t-(slant||0)+.5/n)); const a=lerp(p,q2,.03+rnd()*.06), b=lerp(p,q2,.91+rnd()*.06); d+=`${i?'L':'M'}${f(a[0])} ${f(a[1])}L${f(b[0])} ${f(b[1])}`; } return d; };
  const shade = (q,gap,w,lt,slant) => { const d=scrib(q,gap,slant); return `<path class="sc g" d="${d}" stroke-width="${f(w*.35)}"/><path class="sc k ${lt?'lt':''}" pathLength="1" d="${d}" stroke-width="${w}"/>`; };
  const quad = (cls,q,gap,w,lt,slant) => `<path class="fa ${cls}" d="${wob(q,.8)}"/>${shade(q,gap,w,lt,slant)}`;
  function box(x,y,s,h,o){
    o=o||{}; const r=s/2, z=o.z||0, sw=o.sw||2.2;
    const T=iso(x-r,y-r,h+z),R=iso(x+r,y-r,h+z),B=iso(x+r,y+r,h+z),L=iso(x-r,y+r,h+z),R0=iso(x+r,y-r,z),B0=iso(x+r,y+r,z),L0=iso(x-r,y+r,z);
    return quad('fl',[L,B,B0,L0],o.gap||7,o.w||4,false,.05)+quad('fr',[B,R,R0,B0],o.gap||6,o.w||4.6,false,-.05)+quad('ft',[T,R,B,L],(o.gap||7)*1.5,o.w||4,true,.03)
      +`<path class="ol" stroke-width="${sw}" d="${wob([T,R,R0,B0,L0,L],1.6)}${wob([L,B,R],1.4,1)}${wob([B,B0],1.2,1)}"/><path class="ol two" stroke-width="${sw*.5}" d="${wob([T,R,R0,B0,L0,L].map(p=>[p[0]+j(2),p[1]+j(2)]),2)}"/>`;
  }
  function cyl(x,y,s,h){
    const [cx,cy]=iso(x,y), rx=s*.74, ry=rx*.5, e=(yy)=>`M${f(cx-rx)} ${f(yy)}A${f(rx)} ${f(ry)} 0 1 1 ${f(cx+rx)} ${f(yy)}A${f(rx)} ${f(ry)} 0 1 1 ${f(cx-rx)} ${f(yy)}Z`;
    const body=`M${f(cx-rx)} ${f(cy-h)}V${f(cy)}A${f(rx)} ${f(ry)} 0 0 0 ${f(cx+rx)} ${f(cy)}V${f(cy-h)}A${f(rx)} ${f(ry)} 0 0 1 ${f(cx-rx)} ${f(cy-h)}Z`;
    const q=[[cx-rx,cy-h+6],[cx,cy-h+ry],[cx,cy+ry-2],[cx-rx,cy]], q2=[[cx,cy-h+ry],[cx+rx,cy-h+6],[cx+rx,cy],[cx,cy+ry-2]];
    return `<path class="fa fr" d="${body}"/>${shade(q,7,4,true,0)}${shade(q2,6,4.6,false,0)}<path class="fa ft" d="${e(cy-h)}"/><path class="ol" stroke-width="2.2" d="${body}${e(cy-h)}"/><path class="ol two" stroke-width="1.6" d="M${f(cx-rx)} ${f(cy-h*.45)}A${f(rx)} ${f(ry)} 0 0 0 ${f(cx+rx)} ${f(cy-h*.45)}"/>`;
  }
  /* laje: piso com espessura. x,y = canto; w,d = lados no plano */
  function slab(x,y,w,d,t){
    const T=iso(x,y),R=iso(x+w,y),B=iso(x+w,y+d),L=iso(x,y+d), dn=p=>[p[0],p[1]+t];
    return `<path class="fa fs" d="${wob([L,B,R,dn(R),dn(B),dn(L)],1)}"/>${shade([L,B,dn(B),dn(L)],7,4,false,0)}${shade([B,R,dn(R),dn(B)],6,4.6,false,0)}<path class="fa ft" d="${wob([T,R,B,L],1.5)}"/>${shade([T,R,B,L],26,7,true,.02)}<path class="ol" stroke-width="2.6" d="${wob([T,R,dn(R),dn(B),dn(L),L],2.6)}${wob([L,B,R],2.4,1)}${wob([B,dn(B)],1,1)}"/>`;
  }
  function tag(cx,cy,lines,fs,o){
    o=o||{}; const cw=o.mono?.61:.57, w=Math.max(...lines.map(l=>l.length))*fs*cw+18, lh=fs*1.08, h=lines.length*lh+10;
    return {w,h,s:`<path class="tagb" d="${wob([[cx-w/2,cy],[cx+w/2,cy],[cx+w/2,cy+h],[cx-w/2,cy+h]],1.6)}"/>${lines.map((l,i)=>`<text class="${o.mono?'mo':''}" x="${f(cx)}" y="${f(cy+5+lh*(i+.79))}" text-anchor="middle" font-size="${fs}" font-weight="600">${esc(l)}</text>`).join('')}`};
  }
  const loop = (cx,cy,rx,ry) => { let d=''; for(let i=0;i<=26;i++){ const a=-2+i/26*Math.PI*2.28, k=1+i*.004; d+=`${i?'L':'M'}${f(cx+Math.cos(a)*rx*k+j(1.3))} ${f(cy+Math.sin(a)*ry*k+j(1.3))}`; } return `<path class="red" d="${d}"/>`; };
  /* ligação no piso entre dois pontos do plano */
  function link(a,b,cut,cls){
    const L=Math.hypot(b[0]-a[0],b[1]-a[1]), ca=Array.isArray(cut)?cut[0]:cut, cb=Array.isArray(cut)?cut[1]:cut;
    const pa=lerp(a,b,ca/L), pb=lerp(a,b,1-cb/L), p=iso(...pa), q=iso(...pb), m=lerp(p,q,.5), k=Math.min(7,L*.02), c=[m[0]+j(k),m[1]+j(k)];
    const an=Math.atan2(q[1]-c[1],q[0]-c[0]), hd=s=>`${f(q[0]-15*Math.cos(an+s))} ${f(q[1]-15*Math.sin(an+s))}`;
    const d=`M${f(p[0])} ${f(p[1])}Q${f(c[0])} ${f(c[1])} ${f(q[0])} ${f(q[1])}`;
    const dur=Math.max(1.4,dist(p,q)/75).toFixed(1);
    return {m, s:`<path class="ln ${cls||''}" d="${d}"/><path class="ln ${cls==='danger'?'danger':''}" d="M${hd(.5)}L${f(q[0])} ${f(q[1])}L${hd(-.5)}"/>${cls==='dead'||matchMedia('(prefers-reduced-motion: reduce)').matches?'':`<circle class="pk ${cls||''}" r="${cls==='danger'?8:6.5}"><animateMotion dur="${dur}s" repeatCount="indefinite" path="${d}"/></circle>`}`};
  }
  return {C,N,iso,wob,box,cyl,slab,tag,loop,link,shade,reseed,j,f};
})();

/* ilustração da entrada: o legado só em traço vira um mapa com partes já validadas */
export function sceneSvg(){
  const D=DRAW; D.reseed(23);
  const cab=(x,y,k)=>{ const L=D.iso(-46,46,190); const reel=(u,v)=>`<g transform="matrix(${D.C},${D.N},0,1,${D.f(L[0])},${D.f(L[1])})"><circle cx="${u}" cy="${v}" r="21" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/><circle cx="${u}" cy="${v}" r="6" fill="none" stroke="var(--ink)" stroke-width="2"/><path d="M${u-15} ${v-5}L${u+14} ${v+6}M${u-4} ${v+16}L${u+5} ${v-16}" stroke="var(--ink)" stroke-width="1.4"/></g>`;
    return `<g class="bk" style="--c:var(--faint)" transform="translate(${x} ${y})">${D.box(0,0,92,190)}${k?reel(46,42)+reel(46,100):`<g transform="matrix(${D.C},${D.N},0,1,${D.f(L[0])},${D.f(L[1])})"><path class="ol" stroke-width="2" d="M14 26H78M14 42H60M14 58H74M14 74H50M14 90H70M14 120H78V160H14Z"/></g>`}</g>`; };
  const blk=(x,y,s,h,c,on)=>`<g class="bk ${on===0?'':'col'}" style="--c:var(--d-${c})">${D.box(x,y,s,h)}</g>`;
  const wires=[0,1,2,3,4,5].map(i=>`<path class="ln" d="M${268+D.j(8)} ${250+i*9}C${320+D.j(40)} ${190+i*34+D.j(40)} ${330+D.j(46)} ${330-i*24+D.j(40)} ${404+D.j(10)} ${262+i*5}"/>`).join('');
  return `<svg class="scene" viewBox="0 -24 800 424" aria-hidden="true">${cab(214,224,0)}${cab(112,282,1)}${wires}
   <g transform="translate(584 168)"><g class="sl col" style="--c:var(--d-pre)">${D.slab(0,0,212,212,16)}</g>
   ${D.link([58,58],[154,58],38).s}${D.link([58,58],[58,154],38).s}${D.link([154,58],[154,154],38).s}
   ${blk(58,58,62,64,'trn')}${blk(154,58,62,38,'rel')}${blk(58,154,62,44,'trb')}${blk(154,154,62,70,'pre',0)}</g></svg>`;
}

export function rings(n, state){
  const c = state==='done'?'var(--good)':'var(--d-pre)', D=DRAW; D.reseed(40+n);
  let o=''; for(let i=0;i<=22;i++){ const a=-1.4+i/22*6.9; o+=`${i?'L':'M'}${D.f(19+Math.cos(a)*(15+D.j(.6)))} ${D.f(19+Math.sin(a)*(15+D.j(.6)))}`; }
  const fill = state==='locked'?'':`<path class="sk" d="M9 14L17 6L8 22L25 7L9 28L30 10L14 32L32 16L21 33L32 24" stroke="${c}" stroke-width="3.6" opacity=".8"/>`;
  return `<svg class="rings" viewBox="0 0 38 38" aria-hidden="true">${fill}<path class="sk" d="${o}" stroke="${state==='locked'?'var(--faint)':'var(--ink)'}" stroke-width="1.8" ${state==='locked'?'stroke-dasharray="4 4"':''}/>${state==='done'?'<path class="sk" d="M11 20l6 6L29 11" stroke="var(--ink)" stroke-width="3.2"/>':`<text x="19" y="25" text-anchor="middle" font-size="17" font-weight="700" fill="${state==='locked'?'var(--faint)':'var(--ink)'}" style="paint-order:stroke;stroke:${state==='locked'?'none':'var(--bg)'};stroke-width:2.5px">${n}</text>`}</svg>`;
}
