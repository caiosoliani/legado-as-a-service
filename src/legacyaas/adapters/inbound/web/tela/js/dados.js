/* Os dados que a tela desenha. Tudo vem do servidor: a fonte (árvore e código)
   e o conteúdo de cada versão de camada, que chega nos eventos. Aqui eles são
   postos na forma que as funções de desenho do croqui esperam. */

import { S } from './estado.js';

export const D = {
  fonte:null, CODE:{}, TREE:[],
  CAP:{}, CMPN:{}, RULES:[], INS:{}, GATE:{}, UNK:{},
  DOMAINS:{}, GRP_NAMES:{}, POS:{}, NM:{}, E1:[], IN:{}, STORY:{1:'root'}, TRILHA:[], CORRECOES:{}
};

export function limpar(){
  Object.assign(D, {fonte:null, CODE:{}, TREE:[], CAP:{}, CMPN:{}, RULES:[], INS:{}, GATE:{}, UNK:{},
    DOMAINS:{}, GRP_NAMES:{}, POS:{}, NM:{}, E1:[], IN:{}, STORY:{1:'root'}, TRILHA:[], CORRECOES:{}});
}

export const ruleById = id => D.RULES.find(r=>r.id===id);
export const lowPending = () => D.RULES.filter(r=>r.conf<.9 && S.rules[r.id]==='pend').sort((a,b)=>a.conf-b.conf);

/* Conteúdo de uma camada numa versão (a atual, se não disser qual). */
export function conteudo(n, v){
  const vs = S.versoes[n]; if(!vs) return null;
  return vs[v || S.ver[n]] || null;
}

export function absorverFonte(f){
  D.fonte = f;
  D.CODE = Object.fromEntries(Object.entries(f.codigo||{}).map(([nome,c])=>[nome,
    {start:c.inicio, path:c.caminho, loc:c.total_linhas, author:c.autor, src:c.linhas.join('\n')}]));
  D.TREE = (f.arvore||[]).map(p=>({d:p.pasta, more:p.mais||0,
    files:p.arquivos.map(a=>[a.nome, a.dominio, a.hotspot?1:0, a.segredo?1:0])}));
}

const hot = x => x.hotspot ? {hot:x.hotspot.nivel, hotTxt:x.hotspot.texto} : {};

/* Guarda a versão e refaz o que depende dela. */
export function absorverCamada(n, versao, c){
  (S.versoes[n] = S.versoes[n] || {})[versao] = c;
  if(c.gate) D.GATE[n] = {t:c.gate.titulo, b:c.gate.itens, conf:c.gate.confianca, cta:c.gate.botao,
    adj:(c.gate.ajustes||[]).length?c.gate.ajustes:undefined, adjMain:c.gate.ajuste_principal};
  if(c.layout && c.layout.foco) D.STORY[n] = c.layout.foco;
  if(n===1){
    /* Todas as capacidades já vistas, de qualquer versão: o mapa escolhe quais mostrar. */
    c.capacidades.forEach(k=>{ D.CAP[k.id] = {label:k.nome, d:k.dominio, prog:k.programas, loc:k.linhas, risk:k.risco,
      desc:k.descricao, files:k.arquivos||[], rules:k.regras, dead:!!k.morta, ...hot(k)}; });
    D.GRP_NAMES = Object.fromEntries(c.dominios.map(d=>[d.id, d.nome]));
    const L = c.layout||{};
    D.DOMAINS = L.dominios||{};
    D.POS = Object.fromEntries(Object.entries(L.posicoes||{}).map(([id,p])=>[id,[p.dominio,p.coluna,p.linha]]));
    D.NM = L.rotulos||{};
    D.E1 = (c.ligacoes||[]).map(l=>[l.de,l.para,l.estilo]);
  } else if(n===2){
    c.componentes.forEach(k=>{ D.CMPN[k.id] = {label:k.nome, kind:k.tipo, d:k.dominio, sub:k.descricao, cap:k.capacidade,
      files:k.arquivos||[], rules:k.regras, dead:!!k.morto, ...hot(k)}; });
    D.IN = Object.fromEntries(Object.entries((c.layout||{}).interiores||{}).map(([cap,g])=>[cap, {
      n:g.pecas.map(p=>[p.id,p.coluna,p.linha]),
      e:(g.ligacoes||[]).map(l=>[l.de,l.para,l.rotulo||'',l.estilo]),
      d:(g.portas||[]).map(p=>[p.alvo,p.coluna,p.linha,p.peca,p.sentido,p.rotulo,p.estilo])
    }]));
  } else if(n===4){
    D.RULES = c.regras.map(r=>({id:r.id, cap:r.capacidade, txt:r.texto, f:r.origem.arquivo, a:r.origem.de, b:r.origem.ate,
      extra:r.extra?`${r.extra.arquivo}:${r.extra.linha}`:undefined, conf:r.confianca,
      conflict:!!r.conflito_com, other:r.conflito_com, review:!!r.revisao, dead:!!r.inativa}));
    D.CORRECOES = c.correcoes_sugeridas || {};
    const L = c.layout||{};
    D.TRILHA = ['root', D.STORY[2]||'root', L.foco||'root', L.regra||'root'];
  }
}

/* Componentes de uma versão da camada 2 (para saber o que é código morto nela). */
export function componenteNaVersao(id){
  const c = conteudo(2); const k = c && c.componentes.find(x=>x.id===id);
  return k || null;
}
