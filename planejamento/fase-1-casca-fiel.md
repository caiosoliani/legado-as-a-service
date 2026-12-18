# Fase 1: Casca fiel

Versão 1, 09/12/2026. Fase SDD: **especificação aprovada em 09/12/2026, com as 5 recomendações da seção 10**; próxima etapa, testes. Detalha a Fase 1 do [plano de desenvolvimento](plano-desenvolvimento.md). Estimativa: 7 dias.

## 1. Resultado

O croqui deixa de ser um HTML solto e passa a ser servido pelo FastAPI, em modo demonstração. A tela continua igual, mas tudo o que hoje mora no navegador (roteiro, aprovações, auditoria) passa a vir do servidor e fica salvo no banco. Quem entra é uma pessoa convidada, com login próprio, e a auditoria registra o nome dela.

**Pronto quando:**

1. A jornada completa (entrada, 6 camadas, resumo) é visualmente igual à referência, nos temas claro e escuro, em desktop e celular.
2. Fechar o navegador no meio da camada 3 e abrir de novo retoma do mesmo ponto, com as mesmas aprovações, sugestões, incertezas e auditoria.
3. Reiniciar o servidor no meio de uma camada não perde nada: a camada em andamento recomeça sozinha e as anteriores continuam aprovadas.
4. Só entra quem foi convidado. A senha única da Fase 0 sai.
5. Cada aprovação tem um hash encadeado ao registro anterior, e um teste detecta qualquer alteração na cadeia.

## 2. O que encontrei ao conferir o croqui

| Achado | Consequência | Tratamento |
|---|---|---|
| Todo o roteiro está dentro de uma função JavaScript fechada (`CODE`, `CAP`, `CMPN`, `RULES`, `INS`, `UNK`, `GATE`, `SCRIPT`) | Não dá para ler os dados de fora do HTML | Converter uma vez para arquivos de dados do servidor (seção 5) e provar com teste que os textos da tela não mudaram |
| O estado da jornada (`S`) mistura dois tipos de coisa: o que aconteceu (aprovações, ajustes, regras) e preferências de tela (tema, abas abertas, câmera do mapa) | Salvar tudo no banco seria desperdício; salvar nada perde a jornada | O que aconteceu vai para o servidor; preferências de tela continuam no `localStorage` (seção 4.4) |
| O mapa usa posições fixas (`POS`, `IN`) para desenhar cada capacidade e componente | No modo real, alguém precisa calcular essas posições | Nesta fase, as posições viajam junto com a camada, como "dica de layout". O cálculo automático entra na Fase 3 |
| O hash da auditoria é `Math.random()` | Não prova nada | Hash do conteúdo aprovado, encadeado (seção 4.3) |
| O relógio da demonstração começa em 03/12/2026 14:02 e avança de mentira | A auditoria mostraria horas falsas | Horas reais do servidor. O teste visual mascara relógio e hashes |
| A aprovação da camada 4 aprova em massa 6 regras abaixo de 0,90 (RN-044, RN-118, RN-151, RN-160, RN-207, RN-208) e o par em conflito | Contradiz o aviso da própria tela | Problema 1 da seção 8 do plano, tratado na seção 6 |
| "Junte Compensação e Movimentação" separa Tributos; "Mova CCEXT07 para Tarifas" marca a CPMF como morta | O ajuste faz outra coisa que o pedido | Problema 2, decisão 1 (seção 10) |
| A tela diz 2.031 arquivos; a tabela soma 2.057 (2.013 + 3 + 41) | Número inconsistente | Usar 2.057 em todo lugar |
| Risco do Cheque Especial é 5 no mapa e na sugestão S4, e 4 no roadmap | Número inconsistente | Usar 5 em todo lugar |
| "≈ 5.580 h" no resumo ainda não bate com a planilha do Entregável 03 | Número sem fonte | Fica como está nesta fase, marcado no código como pendente. Reconciliar é trabalho à parte |

## 3. Como fica a arquitetura

```
Navegador: croqui em módulos (sem framework)
   │  REST para ações · SSE para o que o agente vai fazendo
   ▼
FastAPI
   ├─ adapters/inbound/web         telas, login, arquivos estáticos        [novo]
   ├─ adapters/inbound/api/jornada  rotas REST e SSE da jornada             [novo]
   ├─ application/jornada           casos de uso: iniciar, aprovar, ajustar…[novo]
   ├─ domain/jornada                execução, camada, versão, evento, auditoria [novo]
   ├─ adapters/outbound/jornada/demo  provedor que lê o roteiro             [novo]
   └─ adapters/outbound/persistence  repositórios SQLAlchemy               [ampliar]
   ▼
Postgres (Neon) ou SQLite local
```

**O ponto central é o provedor da jornada.** A aplicação pede "rode a camada 2 desta execução" a uma porta (`ProvedorDaJornada`), sem saber quem responde. Nesta fase só existe o `ProvedorDemonstracao`, que lê o roteiro. A partir da Fase 2, um `ProvedorMotor` responde pelas camadas que já tiverem motor. A tela nunca sabe qual dos dois está rodando.

**O núcleo continua agnóstico.** O domínio fala em execução, camada, versão, entidade, regra, sugestão e incerteza. Nomes como SIGECC, CICS ou `TB_TARIFA_COBRADA` só aparecem nos arquivos do roteiro, dentro do adaptador de demonstração. O teste de arquitetura passa a cobrir também `domain/jornada` e `application/jornada`.

## 4. Comportamento

### 4.1 Jornada como sequência de eventos

Tudo o que acontece numa execução vira um **evento** gravado em ordem: o agente disse algo, uma ferramenta rodou, uma sugestão apareceu, uma camada foi aprovada. O estado que a tela mostra é a soma desses eventos.

Por que assim:

- **Retomar é reler.** Ao reabrir o navegador, a tela pede os eventos desde o início e redesenha tudo, sem animação, até o ponto atual.
- **Os dois modos produzem a mesma coisa.** O roteiro e o motor só precisam emitir eventos.
- **A auditoria sai de graça.** Ela é um subconjunto dos eventos, com hash.

| Evento | Quando | Conteúdo principal |
|---|---|---|
| `execucao_iniciada` | Ao escolher o exemplo | Nome da fonte, modo |
| `camada_iniciada` | Começo de cada camada | Número, tentativa |
| `agente_disse` | Mensagem no fluxo da conversa | Texto com citações estruturadas (arquivo, linhas, regra) |
| `agente_pensou` | Bloco "Pensando…" | Texto, duração sugerida |
| `ferramenta` | Cada linha de ferramenta (Detect, Redact, Graph…) | Nome, argumento, resultado, contagem |
| `sugestao` | Nova sugestão de modernização | Id da sugestão |
| `incerteza` | Item novo em "O que ainda não sei" | Camada, texto |
| `camada_pronta` | Fim da camada; abre o gate | Número, versão, conteúdo da camada, indicadores |
| `camada_aprovada` | Aprovação no gate | Número, versão, hash do conteúdo |
| `camada_ajustada` | Ajuste aplicado | Texto do pedido, nova versão |
| `camada_gerada_de_novo` | "Gerar de novo" | Número, versão resultante |
| `regra_decidida` | Aprovar, corrigir ou marcar como decisão de negócio | Id da regra, decisão, texto corrigido |
| `regras_aprovadas_em_lote` | Botão de lote | Ids aprovados |
| `sugestao_decidida` | Guardar no backlog ou descartar | Id, decisão |
| `pergunta` e `resposta` | Conversa com o agente | Texto |
| `pergunta_especialista` | "Perguntar a um especialista" | Incerteza, texto |
| `convivencia_gerada` | Botão do Módulo B no roadmap | Operação |
| `execucao_concluida` | Após aprovar a camada 5 | — |

Todo evento guarda número de sequência, data e hora reais, autor (pessoa ou agente) e tentativa.

### 4.2 Camadas, versões e o que acontece ao reiniciar

| Estado da camada | Significa |
|---|---|
| Bloqueada | A anterior ainda não foi aprovada |
| Liberada | A anterior foi aprovada; esta ainda não começou |
| Rodando | O provedor está emitindo eventos |
| Em revisão | Gate aberto: aprovar, ajustar ou gerar de novo |
| Aprovada | Fixa; a próxima começa |

- **Versões.** Cada conteúdo de camada pronto vira uma versão salva (v1, v2…). Ajustar cria a próxima versão; aprovar fixa a versão atual.
- **Diferenças calculadas.** O botão "Diferenças" compara duas versões pelos ids das entidades: o que entrou, o que saiu e o que mudou. As pílulas "+ IOF" e "− Tributos" passam a ser calculadas, não escritas à mão.
- **Servidor reiniciado.** Ao ligar, o servidor procura camadas em "Rodando" e as recomeça com a tentativa seguinte. A tela só mostra os eventos da tentativa mais recente. Aprovações anteriores não são tocadas.
- **Ritmo.** O provedor de demonstração espera entre um evento e outro, como o croqui faz hoje. O seletor de velocidade continua funcionando e vale para a execução inteira.
- **Duas abas abertas.** As duas recebem os mesmos eventos. Toda ação envia o número do último evento visto; se outra aba agiu antes, a ação é recusada (409) e a tela se atualiza.

### 4.3 Auditoria encadeada

Cada aprovação, ajuste, decisão de regra e decisão de sugestão gera um registro de auditoria com:

```
hash = SHA-256(hash_anterior + JSON canônico {execução, sequência, autor, ação, alvo, hash_do_conteúdo, quando})
```

- `hash_do_conteúdo` é o SHA-256 do conteúdo aprovado (a versão da camada, ou o texto da regra corrigida).
- A cadeia é por execução. O primeiro registro usa um hash anterior fixo, de zeros.
- A tela mostra os 6 primeiros caracteres, como hoje (`#a1b2c3`).
- `GET /api/v1/execucoes/{id}/auditoria/verificacao` refaz a cadeia e responde se está íntegra e, se não estiver, em qual registro quebrou.
- A tabela de auditoria só aceita inclusão. O repositório não tem método de alterar nem apagar.

### 4.4 O que fica no servidor e o que fica no navegador

| No servidor (sobrevive a tudo) | No navegador (`localStorage`) |
|---|---|
| Execuções, eventos, versões das camadas, auditoria | Tema claro ou escuro |
| Decisões de regras e sugestões, textos corrigidos | Velocidade preferida (enviada ao iniciar uma execução) |
| Perguntas ao agente e ao especialista | Modo apresentação |
| Usuários, convites e sessões | Abas abertas, aba ativa, aba do painel inferior, posição do mapa |

### 4.5 Entrada

Igual ao croqui: arrastar um `.zip` ou informar um git mostra o aviso de que esta versão ainda não analisa código enviado e segue com o exemplo. **O arquivo não é enviado ao servidor.** Upload de verdade, com limites e proteção, é Fase 2.

### 4.6 Conversa e especialista

- **Perguntas ao agente** vão ao provedor. O de demonstração responde às três perguntas que o croqui já conhece (tarifa, juros, CPMF). Fora delas, responde que não tem evidência e registra a pergunta como incerteza, como hoje.
- **Perguntar a um especialista** grava a pergunta, que aparece como "aguardando resposta" em "O que ainda não sei". Responder e transformar a resposta em evidência citada fica para a Fase 5.

### 4.7 Login por convite

| Peça | Como funciona |
|---|---|
| Primeiro acesso | Enquanto não existe nenhum usuário, `/primeiro-acesso` pede a `ACESSO_SENHA` que já está no Render e cria a conta de administrador. Depois disso, a página deixa de existir |
| Convite | O administrador abre "Equipe", informa nome, e-mail e papel, e recebe um link de uso único válido por 72 horas. Ele mesmo envia o link, por onde preferir. O app não manda e-mail |
| Aceitar o convite | O link abre uma página para criar a senha (mínimo de 12 caracteres) |
| Entrar | E-mail e senha. Cinco erros seguidos bloqueiam aquele e-mail por 15 minutos |
| Sessão | Cookie `HttpOnly`, `Secure` em produção, `SameSite=Lax`, válido por 12 horas. Ações que alteram dados conferem também o cabeçalho `Origin` |
| Senha guardada | `hashlib.scrypt` da biblioteca padrão do Python, com sal por usuário. Nenhuma dependência nova |
| Papéis | `admin` (convida e desativa pessoas) e `analista` (percorre a jornada). Os dois aprovam camadas |
| Rotas públicas | `GET /health`, a página de login, a de aceitar convite e, só enquanto não houver usuário, a de primeiro acesso |

O `BasicAccessMiddleware` sai. As variáveis `ACESSO_USUARIO` e `ACESSO_SENHA` continuam obrigatórias em produção apenas para o primeiro acesso; depois dele, podem ser trocadas por qualquer valor. Como na Fase 0, sem `ACESSO_SENHA`, o que só é permitido no ambiente local, o app abre sem login: os testes que não tratam de acesso continuam iguais.

A saudação ("Olá, Ana"), o avatar e o autor na auditoria passam a usar o nome e o cargo de quem está logado (decisão 3).

### 4.8 Rotas novas

| Rota | Faz |
|---|---|
| `GET /` | A tela do croqui (logado) ou o login |
| `POST /api/v1/execucoes` | Inicia uma execução com o exemplo |
| `GET /api/v1/execucoes/atual` | A execução mais recente, para retomar |
| `GET /api/v1/execucoes/{id}/eventos` | SSE. Aceita `Last-Event-ID` para continuar de onde parou e manda um comentário a cada 15 s para a conexão não cair |
| `POST /api/v1/execucoes/{id}/camadas/{n}/aprovar` | Aprova a versão atual |
| `POST /api/v1/execucoes/{id}/camadas/{n}/ajustar` | Aplica um ajuste em texto |
| `POST /api/v1/execucoes/{id}/camadas/{n}/gerar-de-novo` | Gera de novo |
| `GET /api/v1/execucoes/{id}/camadas/{n}/versoes/{v}` e `/diferencas?de=1&para=2` | Versão salva e comparação |
| `POST /api/v1/execucoes/{id}/regras/{regra}/decisao` | Aprovar, corrigir ou marcar como decisão de negócio |
| `POST /api/v1/execucoes/{id}/regras/lote` | Aprovação em lote (só confiança ≥ 0,90) |
| `POST /api/v1/execucoes/{id}/sugestoes/{s}/decisao` | Guardar ou descartar |
| `POST /api/v1/execucoes/{id}/perguntas` | Pergunta ao agente |
| `POST /api/v1/execucoes/{id}/especialista` | Pergunta a especialista |
| `POST /api/v1/execucoes/{id}/convivencia` | Gera a configuração do Módulo B (roteirizada nesta fase) |
| `GET /api/v1/execucoes/{id}/auditoria` e `/verificacao` | Registros e verificação da cadeia |
| `/entrar`, `/sair`, `/convite/{token}`, `/primeiro-acesso`, `/equipe` | Login e convites |

"Reiniciar a demonstração" cria uma execução nova. As anteriores ficam no banco.

As rotas atuais (`/api/v1/projects`, convivência, `/dashboard`) continuam funcionando, agora atrás do login. O painel antigo sai de `/` e fica em `/dashboard`.

## 5. Do HTML para o sistema

### Tela

O HTML é dividido sem ser reescrito. O CSS e o desenho do mapa são movidos, não refeitos.

| Hoje, dentro do HTML | Vai para |
|---|---|
| `<style>` (cerca de 800 linhas) | `web/static/css/croqui.css`, sem alterar regras |
| Ícones, `esc`, `$`, formatação | `web/static/js/util.js` |
| `DRAW` e `sceneSvg` | `web/static/js/desenho.js` |
| `MAP` | `web/static/js/mapa.js` |
| `r0` a `r5`, `toolsBar`, `renderSummary` | `web/static/js/camadas.js` |
| Painel inferior, paleta, tema, apresentação | `web/static/js/paineis.js` |
| `S`, `runPhase`, `SCRIPT`, `approvePhase`, `applyAdjust`, `regen` | `web/static/js/jornada.js`, que passa a **aplicar eventos recebidos** em vez de executar o roteiro |
| Chamadas ao servidor | `web/static/js/api.js` (REST e SSE) |

Sem etapa de build: o navegador carrega os módulos JavaScript direto. Funções de desenho recebem dados por parâmetro em vez de ler constantes globais.

### Roteiro

Os dados do croqui viram arquivos JSON em `adapters/outbound/jornada/demo/roteiro/`:

| Arquivo | Conteúdo |
|---|---|
| `fonte.json` | Árvore de arquivos e os 8 trechos de código (`CODE`, `TREE`) |
| `camada-0.json` a `camada-5.json` | Conteúdo de cada camada (capacidades, componentes, matriz, regras, ondas), com dicas de layout do mapa |
| `narrativa.json` | Falas, pensamentos e ferramentas de cada camada (`SCRIPT`), com pausas |
| `gates.json` | Resumo, confiança e ajustes sugeridos de cada gate (`GATE`) |
| `sugestoes.json` e `incertezas.json` | `INS` e `UNK` |
| `ajustes.json` | Resultado roteirizado de cada ajuste aceito (v2 das camadas 1, 2 e 3) |
| `conversa.json` | As três respostas prontas e suas palavras-chave |

A conversão é feita uma vez, à mão e revisada. As citações viram dados (`{"arquivo":"CCTAR01.cbl","de":1214,"ate":1223,"regra":"RN-032"}`) em vez de HTML pronto: a tela monta o botão de citação.

### Referência congelada

O plano pede que o croqui fique congelado, mas a seção 6 corrige números e comportamentos. Por isso a comparação não é com o croqui original:

1. Faço uma cópia, `prototipo/referencia/scionforge-croqui-v1.1.html`, só com as correções da seção 6.
2. Você abre e aprova essa cópia.
3. Ela vira a referência dos testes visuais. Mudança nela, só com sua aprovação.

O croqui original continua intacto em `prototipo/`.

## 6. Correções da seção 8 do plano

| # | Problema | Correção |
|---|---|---|
| 1 | Aprovar a camada 4 aprova tudo | O gate fica bloqueado até que cada regra abaixo de 0,90 tenha decisão individual (aprovar ou corrigir): RN-207, RN-208, RN-160, RN-044 e RN-151. O botão do gate leva à de menor confiança, e a nota lista as que faltam. O par RN-032 × RN-118 já nasce como **decisão de negócio pendente**: fica fora do lote e da aprovação da camada, e aparece assim no roadmap. Ao aprovar a camada, só as pendentes de confiança ≥ 0,90 são aprovadas junto |
| 2 | Ajustes sugeridos que fazem outra coisa | Os botões ficam. Ao escolher um ajuste que não é o principal, o agente responde que, no modo demonstração, só o ajuste principal está roteirizado e que os outros chegam com o motor na Fase 3. Nada muda na camada e nenhuma versão é criada (decisão 1). Texto livre segue a mesma regra: só aplica o ajuste principal se citar o que ele faz (camada 1: separar Tributos; camada 2: CCCPMF01 ou CPMF como código morto; camada 3: Tarifas como dona da tabela) |
| 3 | 2.031 × 2.057 arquivos | 2.057 na preparação e no inventário |
| 4 | Risco do Cheque Especial 5 × 4 | 5 no roadmap |
| 5 | 5.580 horas | Fora desta fase (seção 2) |

## 7. Banco

Uma migração nova, `0002_jornada`, só com inclusões:

| Tabela | Guarda |
|---|---|
| `usuarios` | Nome, e-mail, cargo, papel, hash da senha, ativo, tentativas e bloqueio |
| `convites` | Hash do token (nunca o token), e-mail, papel, validade, uso |
| `sessoes` | Hash do token da sessão, usuário, validade |
| `execucoes` | Fonte, modo, velocidade, autor, criação, conclusão |
| `eventos` | Execução, sequência, tipo, tentativa, autor, conteúdo JSON, data |
| `versoes_camada` | Execução, camada, versão, conteúdo JSON, hash |
| `auditoria` | Execução, sequência, autor, ação, alvo, hash do conteúdo, hash anterior, hash |

O conteúdo dos eventos é JSON (`JSON` no SQLite, `JSONB` no Postgres). O volume é pequeno: uma jornada completa gera cerca de 300 eventos, bem abaixo de 1 MB.

**Backup:** além do *branch* no Neon antes de cada apresentação, um comando local exporta as tabelas da jornada para um arquivo JSON (`python -m legacyaas.ferramentas.exportar`). Ele lê a `DATABASE_URL` do ambiente, nunca de arquivo. Não depende de instalar o cliente do Postgres.

## 8. Testes, escritos antes do código

| # | Teste | Onde roda |
|---|---|---|
| T1 | Domínio: a soma dos eventos produz o estado esperado em cada ponto da jornada | pytest |
| T2 | Domínio: não se aprova camada bloqueada, rodando ou já aprovada; ajuste cria a versão seguinte | pytest |
| T3 | Domínio: o gate da camada 4 fica bloqueado com regras abaixo de 0,90 sem decisão; o par em conflito não conta como aprovado | pytest |
| T4 | Auditoria: a cadeia confere; alterar, apagar ou trocar a ordem de um registro é detectado no registro certo | pytest |
| T5 | Diferenças: v1 × v2 da camada 1 dá "+ IOF, + CPMF, − Tributos" | pytest |
| T6 | Provedor de demonstração: os eventos de cada camada saem na ordem do croqui; o roteiro é válido contra o contrato | pytest |
| T7 | Ação com número de evento desatualizado responde 409 | pytest |
| T8 | Servidor reiniciado com camada "Rodando" recomeça a camada na tentativa seguinte, sem tocar nas aprovadas | pytest, em SQLite e Postgres |
| T9 | SSE: conectar com `Last-Event-ID` entrega só o que falta, na ordem | pytest |
| T10 | Login: primeiro acesso só existe sem usuários e exige a `ACESSO_SENHA`; convite vale uma vez e expira; 5 erros bloqueiam; senha nunca aparece em log nem em resposta | pytest |
| T11 | Todas as rotas, menos as públicas, exigem sessão; ação sem `Origin` válido é recusada | pytest |
| T12 | A migração `0002` sobe do zero e por cima da `0001`, e pode ser repetida | pytest, em SQLite e Postgres |
| T13 | Arquitetura: `domain/jornada` e `application/jornada` não importam framework, banco nem nomes do exemplo | pytest |
| T14 | **Texto igual:** em cada tela principal, o texto visível do sistema é o mesmo da referência | Playwright, no CI |
| T15 | **Visual igual:** capturas das telas principais batem com a referência, com relógio e hashes mascarados e animações desligadas | Playwright, no CI |
| T16 | **Retomada:** percorre até a camada 3, fecha o navegador, abre de novo e confere a tela | Playwright, no CI |

**Telas principais de T14 e T15:** entrada, preparação, gates das camadas 0 a 5, mapa aproximado em uma capacidade, versão v2 com diferenças, tabela de regras com a RN-207 aberta, roadmap, resumo, paleta e as quatro abas do painel inferior. Cada uma em tema claro e escuro, a 1440×900 e a 390×844: cerca de 70 capturas.

O Playwright entra só nas dependências de desenvolvimento e num job próprio do CI. O CI fica cerca de 3 minutos mais lento.

Os testes atuais continuam passando, com uma exceção prevista: os da senha única (`tests/api/test_access.py`) são substituídos pelos de T10 e T11.

## 9. Passos

| PR | Conteúdo | Testes | Dias |
|---|---|---|---|
| 1 | Esta especificação | — | – |
| 2 | Referência v1.1 com as correções da seção 6 | Você aprova visualmente | 0,5 |
| 3 | Domínio da jornada, eventos, versões, diferenças e auditoria | T1 a T5, T13 | 1 |
| 4 | Migração, repositórios e exportação | T8 (parte do banco), T12 | 0,5 |
| 5 | Login por convite, primeiro acesso e equipe | T10, T11 | 1 |
| 6a | Roteiro em JSON, porta do provedor e provedor de demonstração | T6 | 0,5 |
| 6b | Casos de uso, API, SSE e retomada ao ligar | T7, T8, T9 | 1 |
| 7a | Tela em módulos consumindo a API e o SSE; job do Playwright no CI | T14, T16 | 1,5 |
| 7b | Comparação visual nos dois temas e nos dois tamanhos | T15 | 0,5 |
| 8 | Ensaio na URL pública e atualização de `operacao.md` | Critérios da seção 1 | 0,5 |
| | | **Total** | **7** |

Os PRs 3, 4 e 5 não dependem um do outro e podem andar em paralelo, mas os três mexem em `config/container.py`; a migração fica só no PR 4. O 7 depende do 6.

O PR 6 foi dividido em 6a e 6b em 12/12/2026 (decisão 6). O 6b depende do 6a.

O PR 7 foi dividido em 7a e 7b em 12/12/2026 (decisão 13). O 7a depende do 6b; o 7b, do 7a.

## 10. Decisões

Todas decididas em 09/12/2026, conforme a recomendação: 1B, 2A, 3A, 4 e 5 confirmadas.

| # | Decisão | Opções | Recomendação |
|---|---|---|---|
| 1 | Os dois ajustes sugeridos que fazem a coisa errada | A. Roteirizar o resultado certo de cada um (mais 1 dia: exige desenhar a v2 do mapa para a junção). B. Manter os botões, mas responder com honestidade que, no modo demonstração, só o ajuste principal está roteirizado e que os outros chegam com o motor na Fase 3. C. Remover os botões | **B**: a tela não fica diferente e nada mente |
| 2 | Quem vê cada execução | A. Todo o grupo vê todas, e a auditoria mostra quem fez cada coisa. B. Cada pessoa vê só as suas | **A**: na banca, uma pessoa pode retomar o que outra começou |
| 3 | Nome na saudação e na auditoria | A. Quem está logado, com o cargo cadastrado no convite. B. Manter a persona "Ana Ribeiro, Arquiteta de Soluções" | **A**: é o motivo de ter login. Para o pitch, basta convidar a pessoa com o cargo desejado |
| 4 | Números corrigidos | 2.057 arquivos e risco 5 para o Cheque Especial | Confirmar |
| 5 | Regras da camada 4 | Decisão individual abaixo de 0,90; RN-032 × RN-118 como decisão de negócio pendente | Confirmar |

Decididas em 12/12/2026, antes dos testes do PR 6, conforme a recomendação:

| # | Decisão | Escolha |
|---|---|---|
| 6 | Tamanho do PR 6 | Dividir: **6a** traz o roteiro em JSON, a porta `ProvedorDaJornada` e o `ProvedorDemonstracao` (T6); **6b** traz os casos de uso, a API, o SSE e a retomada (T7 a T9) |
| 7 | Texto das falas | Marcação mínima: `**negrito**`, listas com `- `, parágrafos por linha em branco e marcadores `{{c1}}` que apontam para `refs` (citação de código ou segredo mascarado). Nenhum HTML sai do servidor; a tela escapa todo o resto |
| 8 | Ritmo e execução | A pausa viaja em cada passo (`pausa_ms`); quem espera é a aplicação, com relógio injetado (zero nos testes). A camada roda como tarefa `asyncio` no próprio processo, sem fila nem worker |

Decididas em 12/12/2026, antes dos testes do PR 6b, conforme a recomendação:

| # | Decisão | Escolha |
|---|---|---|
| 9 | Quando uma ação é recusada (409) | Só se, depois do último evento que a aba viu, houve evento de pessoa ou mudança de estado de camada. Falas, pensamentos e ferramentas do agente não contam |
| 10 | Autor gravado | O id do usuário, que entra no hash da auditoria. Nome e cargo são resolvidos na leitura. Sem login (só local), o autor é `local` |
| 11 | Quem inicia a próxima camada | O servidor: aprovar a camada n inicia a n+1, com as pausas do croqui (2,3 s após as camadas 1 e 2; 0,7 s nas demais). Enquanto o agente trabalha numa camada, aprovar, ajustar e gerar de novo nela respondem 409 |
| 12 | Peças fora da seção 4.8 | Rota `GET /api/v1/execucoes/{id}/fonte` (árvore e código para a tela) e a velocidade gravada em `execucao_iniciada` |

**Pendente para o 6b:** no croqui, a camada 5 guarda no backlog toda sugestão ainda não decidida ("Consolidate"). Como `sugestao_decidida` só sai de comando da jornada, o caso de uso de rodar a camada 5 é quem emite essas decisões, com o agente como autor.

Decididas em 12/12/2026, antes dos testes do PR 7, conforme a recomendação:

| # | Decisão | Escolha |
|---|---|---|
| 13 | Tamanho do PR 7 | Dividir: **7a** traz a tela em módulos consumindo a API e o SSE, o job do Playwright no CI, T14 e T16; **7b** traz T15 (as cerca de 70 capturas, com máscaras) |
| 14 | Com o que T14 e T15 comparam | Ao vivo: o teste abre a referência v1.1 e o sistema no mesmo navegador, leva os dois ao mesmo ponto e compara. A referência anda com o relógio do Playwright; o sistema, com pausas zero. Nenhum PNG no repositório |
| 15 | Linguagem do Playwright | Python (`pytest-playwright`), só nas dependências de desenvolvimento. O projeto continua sem Node e sem build |
| 16 | Quem está logado nos testes de tela | O teste cria, pelo primeiro acesso, a conta "Ana Ribeiro, Arquiteta de Soluções". Saudação, avatar e autor batem com a referência; só relógio e hashes são mascarados |
| 17 | O job novo no CI | Vira o 5º check obrigatório da `main` no merge do 7a. A proteção da branch é alterada pelo usuário, no GitHub |

## 11. Fora desta fase

- Upload real de `.zip` e clone git, limites e proteção: Fase 2.
- Qualquer número calculado a partir de código: Fases 2 a 5.
- Cálculo automático das posições do mapa: Fase 3.
- Resposta do especialista virando evidência: Fase 5.
- Pacote `.zip` para download e ligação real com o Módulo B: Fase 6.
- Envio de e-mail de convite, recuperação de senha por e-mail e login com Google ou GitHub. Se alguém esquecer a senha, o administrador gera um convite novo.
- Reconciliar as 5.580 horas com a planilha do Entregável 03.

## 12. O que vem depois

A Fase 2 encontra o contrato do provedor pronto: basta um `ProvedorMotor` responder pela camada 0 com eventos no mesmo formato. Em paralelo, a especificação do mini-SIGECC e do gabarito já está sendo escrita em outra sessão.
