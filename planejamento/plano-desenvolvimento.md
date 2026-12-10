# Scionforge: plano de desenvolvimento

Versão 1, 07/12/2026. Fase SDD: **1 (especificação), aguardando revisão**. Nenhum código de produção começa antes do seu ok.

## 1. Objetivo

Transformar o protótipo em sistema, com o mesmo fluxo e a mesma aparência dos HTMLs: enviar o código, percorrer as 6 camadas, aprovar cada uma e sair com o roadmap e a configuração de convivência.

**Referência:** `prototipo/scionforge-croqui.html`. Comparei os dois HTMLs: regras, gates, sugestões e incertezas são idênticos; no roteiro muda uma frase. A diferença está no visual e no mapa com zoom, que só existe no croqui.

**Pronto quando:** uma pessoa do grupo abre a URL pública, envia o `.zip` do SIGECC de exemplo, aprova as 6 camadas e baixa o pacote. Tudo fica salvo, e toda regra aponta arquivo e linha.

## 2. Estratégia: estrangular o próprio protótipo

Hoje o HTML carrega os dados e o roteiro dentro dele. A tela passa a receber tudo do servidor, que tem dois modos:

| Modo | De onde vêm os dados | Para que serve |
|---|---|---|
| **Demonstração** | Roteiro atual do HTML, guardado como dados no servidor | Pitch: 1,18 milhão de linhas, mesmos textos e números |
| **Real** | Motor analisando o código enviado | Produto: números calculados na hora |

A tela não sabe qual modo está rodando. Cada camada troca de roteiro para motor quando fica pronta, e a versão online continua apresentável desde a Fase 1.

## 3. Ponto de partida

**Já existe:** API FastAPI, arquitetura hexagonal, redação por regex, revisão de regras, convivência com shadow, canary e paridade, e 120 testes passando (rodados em 07/12/2026).

**Falta:** o parser COBOL é simples (143 linhas, um único adaptador), os dados somem ao reiniciar e não há login, CI, contêiner nem servidor. As camadas 0, 1, 2, 3 e 5 não existem no motor.

## 4. Do HTML para o sistema

| Tela | O que o HTML faz hoje | O que será construído |
|---|---|---|
| Entrada | Aceita `.zip` e git, mas ignora o conteúdo | Upload de `.zip` e clone de repositório git público |
| Preparação | Cinco passos cronometrados | Os mesmos passos, com progresso real |
| 0 Inventário | Números fixos | Adaptadores, contagem, redação, idade e autoria do código |
| 1 Capacidades | 11 capacidades fixas | Grafo de chamadas, agrupamento e nomes sugeridos |
| 2 Componentes | 18 componentes fixos | Programas, transações, jobs, tabelas e copybooks com suas ligações |
| 3 Fluxos e dados | Matriz CRUD e janela batch fixas | Matriz a partir do SQL; sequência a partir do JCL |
| 4 Regras | 12 regras fixas | Extração com citação, confiança, conflito, edição e lote |
| 5 Roadmap | 4 ondas fixas | Ondas por acoplamento, valor e risco; YAML ligado ao Módulo B |
| Gate: ajustar | Todo texto gera o mesmo resultado | Comandos: separar, juntar, mover, marcar como morto, definir dono |
| Gate: gerar de novo | Resposta pronta | Nova execução, comparada com a anterior |
| v1, v2 e diferenças | Só nas camadas 1 a 3, fixo | Versões salvas e comparação calculada |
| Painel inferior | Listas em memória | Sugestões, incertezas, atividade e auditoria salvas |
| Auditoria | Hash aleatório | Hash do conteúdo aprovado, encadeado ao registro anterior |
| Conversa com o agente | Três respostas prontas | Busca nas evidências; sem evidência, vira incerteza |
| Perguntar a especialista | Só um aviso na tela | Pergunta salva; a resposta vira evidência citada |
| Resumo | Lista de arquivos sem download | Pacote `.zip` com diagramas, regras, CRUD, backlog, relatório e auditoria |

Tema claro e escuro, modo apresentação, Ctrl+K, atalhos e navegação do mapa continuam como estão.

### O que o código-fonte sozinho não informa

Estes dados aparecem no protótipo, mas não dá para extraí-los de um `.zip` de código:

- duração dos jobs (os 40 minutos da CPMF);
- volume de transações e tamanho das tabelas;
- valor dos parâmetros em produção ("desligado desde 2008");
- exposição de R$ 1,3 milhão e aposentadoria do Valdir.

**Solução:** um arquivo opcional `evidencias.yaml`, enviado junto com o código. Cada dado traz a fonte e aparece na tela como "informado", separado do que foi "lido no código". Sem o arquivo, o item vai para "O que ainda não sei".

### SIGECC de exemplo

O SIGECC não existe como código: o HTML só tem oito trechos. Vamos escrever um **mini-SIGECC** com cerca de 45 arquivos e 6 mil linhas, contendo os mesmos achados (tarifa divergente, CPMF morta, autor único, CALL dinâmico, senha no JCL). Um gabarito com as respostas corretas mede o acerto do motor.

No modo real, os números serão os do mini-SIGECC, não 1,18 milhão de linhas.

## 5. Arquitetura

```
Navegador (HTML/CSS/JS do croqui, em módulos, sem framework)
   │  REST para ações · SSE para o progresso do agente
   ▼
FastAPI (um contêiner)
   ├─ Jornada: execução, camada, versão, gate, auditoria      [novo]
   ├─ Provedor da jornada: roteiro (demo) ou motor (real)     [novo]
   ├─ Módulo A: adaptadores → IR canônica → regras            [ampliar]
   └─ Módulo B: shadow, canary, paridade                      [existe]
   ▼
Postgres: execuções, eventos, versões, auditoria, código já redigido
```

- **Frontend sem React.** Reescrever a tela arriscaria perder a fidelidade. O CSS e o desenho do mapa são movidos, não refeitos.
- **Um processo só.** Cada camada é uma tarefa salva no banco; se o servidor reiniciar, a camada em andamento recomeça.
- **Eventos gravados.** Fechar e reabrir o navegador retoma a jornada do mesmo ponto.
- **Núcleo agnóstico.** O domínio fala em ponto de entrada, programa, definição compartilhada, job e repositório de dados. CICS, JCL e DB2 ficam nos adaptadores, e o teste de arquitetura continua valendo.
- **IA plugável.** A estrutura vem do parser; a IA só nomeia e explica. A heurística gratuita é o padrão.

## 6. Infraestrutura básica

| Peça | Escolha | Custo | Limite que importa |
|---|---|---|---|
| Código e CI | GitHub + Actions | R$ 0 | Repositório público desde 09/12/2026: Actions sem cota e `main` protegida. Ver [Fase 0](fase-0-fundacao.md), seção 1 |
| Imagem | Dockerfile, montada no Render | R$ 0 | Não exige Docker no seu notebook |
| Aplicação | Render, plano Free | R$ 0 | 512 MB, 0,1 CPU; dorme após 15 min e leva cerca de 1 min para acordar; disco temporário |
| Banco | Neon, plano Free | R$ 0 | 1 GB por projeto; pausa após 5 min sem uso |
| Banco local | SQLite | R$ 0 | O CI testa também em Postgres |
| Protótipo estático | GitHub Pages | R$ 0 | Plano B do pitch; **fora do ar (404) em 07/12/2026** |
| IA | Claude API, desligada por padrão | Ver abaixo | Teto de gasto na conta |

O banco fica no Neon porque o Postgres gratuito do Render expira em 30 dias. Limites consultados em 07/12/2026: [Render](https://render.com/docs/free), [Neon](https://neon.com/faqs/free-plan-limits-and-quotas) e [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Confirme na criação das contas.

### Ordem de subida

1. **Repositório:** proteger a `main`, usar branch e PR.
2. **CI:** testes, teste de arquitetura, lint e busca de segredos em cada PR.
3. **Configuração:** variáveis de ambiente e `.env.example`; nenhum segredo no git.
4. **Contêiner:** Dockerfile, montado e testado no CI.
5. **Banco:** projeto no Neon; migrações com Alembic, aplicadas pelo GitHub Actions antes do deploy.
6. **Aplicação:** serviço no Render com `render.yaml` e verificação em `/health`.
7. **Entrega:** merge na `main` com CI verde publica sozinho; voltar atrás é republicar a versão anterior.
8. **Operação:** logs sem código-fonte, backup por `pg_dump` antes de cada apresentação e roteiro para acordar o servidor.

**Você precisa fazer:** criar as contas no Render e no Neon e cadastrar os segredos. Eu preparo os arquivos e o passo a passo.

### Segurança mínima

- Login por convite individual, para a auditoria registrar quem aprovou de verdade.
- O código original fica em pasta temporária, é redigido e apagado. Só a versão redigida vai para o banco.
- `.zip` com limite de 20 MB na versão online (o HTML diz 2 GB), proteção contra zip bomb e caminhos maliciosos.
- Git apenas por HTTPS e em provedores permitidos. Código enviado nunca é executado.
- Comentários no código são tratados como dados, nunca como instruções para a IA.
- Só código fictício ou público no ambiente gratuito. Nada de cliente real.

### Custo da IA, se for ligada

Para o mini-SIGECC, estimo 250 mil tokens de entrada e 80 mil de saída por análise completa. Com Claude Opus 5.5 (US$ 4 e US$ 20 por milhão), dá **cerca de US$ 2,60 por análise**. Respostas guardadas por hash do arquivo evitam pagar duas vezes pelo mesmo código. É uma estimativa: a Fase 5 começa medindo os tokens reais.

## 7. Fases

Cada fase segue o SDD: especificação, sua revisão, testes e implementação. O esforço está em dias de uma pessoa dedicada, com apoio de IA. É estimativa inicial, revista ao fim de cada fase.

| Fase | Entrega | Pronto quando | Dias |
|---|---|---|---|
| **0. Fundação** | CI, contêiner, banco, migrações e deploy | O app atual abre na URL pública e um PR com teste quebrado é barrado | 3 |
| **1. Casca fiel** | Croqui servido pelo FastAPI em modo demonstração, login, jornada e auditoria salvas | A jornada é visualmente igual ao HTML e sobrevive a fechar o navegador e reiniciar o servidor | 7 |
| **2. Inventário real** | Mini-SIGECC, gabarito, upload, git, 5 adaptadores, redação e camada 0 | Contagens batem com o gabarito e nenhum segredo plantado chega ao banco ou aos logs | 8 |
| **3. Capacidades e componentes** | Grafo, agrupamento, camadas 1 e 2, ajustes, versões e diferenças | O mapa nasce do código; separar Tributos gera a v2 e muda a camada 2 | 10 |
| **4. Fluxos e dados** | Matriz CRUD, sequência batch e `evidencias.yaml` | O motor encontra sozinho os dois escritores de `TB_TARIFA_COBRADA` | 5 |
| **5. Regras** | Extração, confiança, conflitos, revisão, conversa e adaptador Claude opcional | Acha R$ 18,90 × R$ 19,40, toda citação confere e pelo menos 10 das 12 regras do gabarito aparecem | 9 |
| **6. Roadmap e convivência** | Ondas, YAML, ligação com o Módulo B e pacote para download | O YAML aprovado cria a operação `calcular-tarifa` em shadow e o painel mostra a paridade | 7 |
| **7. Ensaio geral** | Acessibilidade, desempenho, segurança, backup e roteiro | Três jornadas completas seguidas sem erro, na URL pública | 4 |
| | | **Total** | **53** |

**Dependências:** 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7. Depois da Fase 1, uma pessoa pode escrever o mini-SIGECC enquanto outra cuida da tela.

**Se o prazo apertar:**
- **Mínimo (10 dias, Fases 0 e 1):** sistema online, com login e dados salvos, em modo demonstração.
- **Recomendado para a banca (42 dias, Fases 0 a 5):** motor real até as regras; roadmap ainda roteirizado.
- **Completo:** 53 dias.

### Como garantir que ficou igual

- **Playwright** percorre a jornada no HTML original e no sistema e compara as telas principais, nos temas claro e escuro, em desktop e celular.
- O HTML de referência fica congelado. Mudança visual só com a sua aprovação.
- Um teste confere se os números do modo demonstração são os mesmos do HTML.

## 8. Problemas do HTML que eu não copiaria

1. **Aprovação da camada 4.** O botão aprova todas as regras pendentes, inclusive as de confiança média e as duas em conflito. Isso contradiz o aviso "aprovação em lote só vale para confiança alta". Proposta: exigir decisão individual nas regras abaixo de 0,90 e registrar o conflito como decisão de negócio pendente.
2. **Ajuste sugerido errado.** "Junte Compensação e Movimentação" executa a separação de Tributos. Algo parecido ocorre com "Mova CCEXT07 para Tarifas", que marca a CPMF como código morto.
3. **Total de arquivos.** A tela diz 2.031, mas a tabela soma 2.057 (2.013 + 3 + 41).
4. **Risco do Cheque Especial.** É 5 no mapa e 4 no roadmap.
5. **Horas poupadas.** As 5.580 horas ainda não foram reconciliadas com a planilha do Entregável 03.

## 9. Riscos

| Risco | Como tratar |
|---|---|
| Servidor dormindo ou lento na banca | Acordar 10 min antes; rodar localmente; GitHub Pages como reserva |
| Agrupamento ruim sem IA | Ajuste humano faz parte do produto; comparar heurística e Claude com o gabarito |
| Parser não cobrir COBOL real | Declarar o subconjunto suportado; o que não for lido vira incerteza |
| Motor ajustado só ao mini-SIGECC | Testar também com um repositório COBOL público |
| Escopo maior que o prazo | Cortes da seção 7, decididos ao fim de cada fase |

## 10. Decisões para você confirmar

| # | Decisão | Recomendação |
|---|---|---|
| 1 | Visual de referência | Croqui |
| 2 | Problemas da seção 8 | Corrigir |
| 3 | Hospedagem | Render + Neon, gratuitos |
| 4 | IA real | Desligada até a Fase 5 |
| 5 | Escopo para a banca | Fases 0 a 5; depende da data e de quantas pessoas vão desenvolver |

**Próximo passo:** revisar a [especificação da Fase 0](fase-0-fundacao.md). Ela segue as recomendações acima; depois do ok vêm os testes e a subida da infraestrutura.
