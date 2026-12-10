# Fase 0: Fundação

Versão 1, 07/12/2026. Fase SDD: **concluída; 5 de 5 critérios cumpridos em 09/12/2026**. Detalha a Fase 0 do [plano de desenvolvimento](plano-desenvolvimento.md). Estimativa: 3 dias.

## 1. Resultado

O app que já existe abre em uma URL pública, protegido por senha, e cada mudança passa por testes antes de chegar lá. Nenhuma tela nova: o croqui entra na Fase 1.

**Pronto quando:**

1. A URL pública pede senha e, com ela, mostra o painel atual.
2. Um PR com teste quebrado não pode ser mesclado.
3. Um merge na `main` publica sozinho, e `/health` mostra o commit publicado.
4. O app publicado consegue consultar o Neon.
5. Voltar à versão anterior foi ensaiado uma vez e funcionou.

### Situação em 09/12/2026

| # | Critério | Resultado |
|---|---|---|
| 1 | URL pública com senha | Cumprido: https://scionforge.onrender.com responde 401 sem senha e abre o painel com ela |
| 2 | PR quebrado não pode ser mesclado | Cumprido: o repositório ficou público e a `main` foi protegida. O PR 8, com um teste falhando de propósito, ficou com o merge bloqueado e foi fechado |
| 3 | Merge publica sozinho | Cumprido: o PR 6 foi publicado em cerca de 75 s, com migração no Neon |
| 4 | App publicado consulta o Neon | Cumprido: `/health/banco` respondeu `ok` |
| 5 | Volta à versão anterior ensaiada | Cumprido: rollback no Render em cerca de 22 s; republicação pelo job **Publicar** em cerca de 42 s |

Desvios:

- O banco no Neon foi criado com Postgres 18, e o CI passou a testar na mesma versão.
- A decisão 1 ficou com a opção B: o repositório foi tornado público.

### Proteções ligadas no GitHub

| Onde | O que |
|---|---|
| `main` | Só entra por PR; exige os quatro checks verdes (testes e lint, instalação limpa, busca de segredos, contêiner) com a branch atualizada; conversas resolvidas; sem exceção para administradores; sem *force push* nem exclusão. Zero aprovações, porque o GitHub não deixa aprovar o próprio PR |
| Segurança | Relato privado de vulnerabilidades, grafo de dependências, alertas do Dependabot e de malware, atualizações de segurança agrupadas, varredura de segredos com bloqueio no push, CodeQL em Python e Actions |
| Actions | Só actions do GitHub, fixadas por SHA; token só de leitura; Actions não cria nem aprova PR; PR de fork de terceiros só roda com aprovação |
| Geral | Branch apagada após o merge, sugestão de atualizar a branch do PR, releases imutáveis; Wiki desligada |

Ficaram de fora as varreduras por IA, que gastam créditos.

## 2. O que encontrei ao conferir o projeto

| Achado | Consequência | Tratamento |
|---|---|---|
| O repositório exige login para ser lido, ou seja, tudo indica que é **privado**. O plano supunha público | No GitHub Free, proteger a `main` só funciona em repositório público | Decisão 1, na seção 8 |
| O GitHub Pages responde **404** | O plano B do pitch não está no ar | Também depende da decisão 1 |
| `pyproject.toml` não declara nenhuma dependência de execução | Em uma máquina limpa, o app não abre | Passo 1 |
| A API não tem login e aceita upload | Publicada assim, qualquer pessoa enviaria arquivos | Senha única até o login da Fase 1 |
| O projeto enviado é guardado com o código original, sem redação | Gravar isso no banco quebraria a regra de segurança do plano | Nada do domínio vai para o banco nesta fase |
| `scionforge-croqui.html`, a referência visual, não está no git | Pode se perder | Entra no primeiro PR |
| Não há Docker nem `gh` neste notebook | A imagem não pode ser testada aqui | O CI monta e liga o contêiner |

Os 120 testes passam, em Python 3.14.

## 3. Como uma mudança chega ao ar

```
branch → PR → CI (testes, lint, segredos, contêiner) → merge na main
                                                          │
        CI de novo → migração no Neon → deploy no Render → confere /health
```

Se uma etapa falha, as seguintes não rodam. Mesmo sem proteção da `main`, código com teste quebrado não chega à URL.

**Por que a migração roda no GitHub Actions:**

- O comando de pré-deploy do Render é [só para planos pagos](https://render.com/docs/deploys).
- Se ela rodasse ao ligar o app, voltar para uma versão antiga falharia: o código antigo não reconheceria a migração mais nova.

**Regra para migrações:** só acrescentar. Remover ou renomear coluna exige duas publicações, para a versão anterior continuar funcionando.

## 4. Comportamento

### Configuração

| Variável | Local | Produção |
|---|---|---|
| `AMBIENTE` | `local` (padrão do código) | `prod` (já vem no contêiner) |
| `DATABASE_URL` | SQLite, se ausente | Obrigatória |
| `ACESSO_USUARIO` e `ACESSO_SENHA` | Opcionais | Obrigatórias |

Em `prod`, se faltar uma variável obrigatória, o app não liga e o erro diz qual é, sem mostrar valores.

### Rotas

| Rota | Senha | Resposta |
|---|---|---|
| `GET /health` | Não | `status` e `versao` (commit). **Não consulta o banco**, para as verificações do Render não manterem o Neon acordado |
| `GET /health/banco` | Sim | 200 se o banco responde; 503, sem detalhes internos, se não responde |
| Todas as outras, inclusive `/docs` | Sim | Igual a hoje |

A senha usa HTTP Basic, e o navegador a reenvia sozinho nas chamadas do painel. Ela será removida quando o login por convite da Fase 1 entrar.

### Banco

SQLAlchemy e Alembic, com uma migração inicial vazia. Ela prova o caminho até o Neon; as primeiras tabelas nascem na Fase 1, junto com a jornada. Esse código fica em `adapters/outbound/persistence/`, e o teste de arquitetura continua barrando SQLAlchemy no domínio e na aplicação.

## 5. Testes, escritos antes do código

| # | Teste | Onde roda |
|---|---|---|
| T1 | Sem variáveis, o app local abre com SQLite e sem senha | pytest |
| T2 | Em `prod`, faltar cada variável obrigatória impede o início, e o erro não contém segredo | pytest |
| T3 | Em `prod`, `/`, `/docs`, `/openapi.json` e um POST respondem 401 sem senha ou com senha errada | pytest |
| T4 | Com a senha certa, o painel abre | pytest |
| T5 | `/health` responde sem senha, traz a versão e funciona com o banco fora do ar | pytest |
| T6 | `/health/banco` responde 200 com o banco no ar e 503 com ele fora, sem vazar a URL | pytest |
| T7 | A migração sobe do zero e pode ser repetida sem erro | pytest, em SQLite e Postgres |
| T8 | Instalação limpa a partir do `pyproject.toml` importa o app | CI |
| T9 | O contêiner liga como usuário sem privilégios e responde em `/health` | CI |
| T10 | Nenhum segredo no repositório nem no histórico | CI, com gitleaks |

Os 120 testes atuais continuam passando. Os segredos falsos dos testes de redação podem disparar o T10; nesse caso, a exceção vale só para aquele achado, nunca para a pasta toda.

## 6. Passos

| PR | Conteúdo | Quem | Dias |
|---|---|---|---|
| 1 | Croqui e `planejamento/` no git; dependências declaradas e travadas; CI com testes, lint e segredos | Claude | 0,5 |
| – | Resolver a decisão 1 e, se disponível, proteger a `main` | Você | – |
| 2 | Configuração, senha e `/health` (T1 a T5) | Claude | 0,5 |
| 3 | Banco, migração e `/health/banco` (T6 e T7) | Claude | 0,5 |
| 4 | `Dockerfile`, `.dockerignore` e teste do contêiner (T9) | Claude | 0,5 |
| – | Criar contas e cadastrar segredos (seção 7) | Você | – |
| 5 | `render.yaml`, job de publicação e `operacao.md` com deploy, retorno e backup | Claude | 0,5 |
| – | Ensaio: PR quebrado, publicação, retorno à versão anterior | Juntos | 0,5 |

Os PRs 1 a 4 não dependem de nenhuma conta nova.

**Arquivos novos:** `.github/workflows/ci.yml`, `Dockerfile`, `.dockerignore`, `render.yaml`, `.env.example`, `alembic.ini`, `migrations/`, `src/legacyaas/config/settings.py`, `planejamento/operacao.md`.
**Alterados:** `pyproject.toml`, `app.py`, `README.md`.

## 7. O que só você pode fazer

Passo a passo completo em [operacao.md](operacao.md).

1. **Neon:** criar um projeto em US East (N. Virginia) e copiar a URL de conexão direta, sem *pooler*.
2. **Render:** criar a conta, ligar ao repositório e criar o serviço pelo `render.yaml`, também em Virginia.
3. **Segredos no Render:** `DATABASE_URL`, `ACESSO_USUARIO` e `ACESSO_SENHA`.
4. **No GitHub:** segredos `DATABASE_URL` e `RENDER_DEPLOY_HOOK`, e a variável `APP_URL`.
5. **Proteção da `main`:** exigir PR e CI verde, inclusive para administradores, com **zero aprovações obrigatórias**. O GitHub não deixa aprovar o próprio PR, e você ficaria travado.

Cadastre os segredos direto nos sites. Não cole nenhum deles no chat nem em arquivos. Sem cartão cadastrado, o Render [suspende o serviço](https://render.com/docs/free) se a cota acabar, em vez de cobrar.

## 8. Decisão pendente

**1. O que fazer com o repositório privado?** Decidido em 09/12/2026: opção B, repositório público.

| Opção | Ganha | Custo |
|---|---|---|
| **A. Continuar privado e pedir o GitHub Education** (recomendada) | Com o GitHub Pro: proteção da `main` e Pages | R$ 0, se a matrícula na FIAP for aceita; pode demorar |
| B. Tornar público | Proteção da `main`, Pages e Actions sem limite, na hora | Expõe planilha, racional e decisões do Entregável 03, inclusive no histórico. O grupo precisa concordar |
| C. Continuar privado no plano Free | Nada a fazer | Sem proteção da `main` e sem Pages; o critério 2 não é cumprido |

Comece pela A. Enquanto a resposta não vem, o CI ainda impede que código quebrado seja publicado. Em A e B, o Pages precisa ser ativado, e o site será público.

## 9. Fora desta fase

- Tela do croqui, login por convite, jornada e auditoria salvas: Fase 1.
- Limite de upload e proteção contra zip malicioso: Fase 2. Até lá, só arquivos de exemplo no ambiente online.
- Ajustes ao plano: sem `compose.yaml`, porque ninguém usaria agora, e sem ramo `dev` no Neon, porque o SQLite local e o Postgres do CI já cobrem esse papel.

## 10. O que vem depois

A Fase 1 recebe publicação automática, banco com migrações e configuração pronta. A especificação dela começa por três itens: formato dos eventos da jornada, tabelas de auditoria e extração do roteiro do croqui para dados.
