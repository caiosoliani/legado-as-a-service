/* Chamadas ao servidor: REST para ações e leituras, SSE para os eventos. */

const BASE = '/api/v1';
const TIPOS = ['execucao_iniciada','camada_iniciada','agente_disse','agente_pensou','ferramenta','sugestao','incerteza',
  'camada_pronta','camada_aprovada','camada_ajustada','camada_gerada_de_novo','regra_decidida','regras_aprovadas_em_lote',
  'sugestao_decidida','pergunta','resposta','pergunta_especialista','convivencia_gerada','execucao_concluida'];

/* Quantas requisições estão no ar. Os testes de tela esperam chegar a zero. */
let pendentes = 0;
window.sfPendente = () => pendentes;

async function chamar(metodo, caminho, corpo){
  pendentes++;
  try{
    const r = await fetch(BASE+caminho, {
      method:metodo, credentials:'same-origin',
      headers: corpo ? {'Content-Type':'application/json'} : {},
      body: corpo ? JSON.stringify(corpo) : undefined
    });
    if(r.status===401){ location.href='/entrar'; return {ok:false, status:401, dados:null}; }
    let dados = null; try{ dados = await r.json(); }catch(e){}
    return {ok:r.ok, status:r.status, dados};
  }catch(e){
    return {ok:false, status:0, dados:null};
  }finally{ pendentes--; }
}

const ou = r => r.ok ? r.dados : null;
export const fonteDoExemplo = async () => ou(await chamar('GET', '/fonte'));
export const execucaoAtual = async () => ou(await chamar('GET', '/execucoes/atual'));
export const iniciar = async velocidade => ou(await chamar('POST', '/execucoes', {velocidade}));
export const auditoria = async id => ou(await chamar('GET', `/execucoes/${id}/auditoria`));
export const agir = (id, caminho, corpo) => chamar('POST', `/execucoes/${id}${caminho}`, corpo);

/* O navegador reconecta sozinho e manda o Last-Event-ID: o servidor entrega só o que falta. */
export function eventos(id, desde, aoReceber){
  const fonte = new EventSource(`${BASE}/execucoes/${id}/eventos?desde=${desde}`);
  TIPOS.forEach(t=>fonte.addEventListener(t, m=>aoReceber(JSON.parse(m.data))));
  return fonte;
}
