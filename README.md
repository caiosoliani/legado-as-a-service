# Legado as-a-Service (LaaS) — Módulo A: Motor de Extração de Regras

> Modernização de sistemas legados assistida por IA, orientada a contexto e **agnóstica de linguagem** — construída com Spec-Driven Development (SDD) e Clean/Hexagonal Architecture.

Este repositório é o **Módulo A** da plataforma LaaS: um motor de **engenharia reversa** que lê código legado (COBOL, hoje), extrai as **regras de negócio ocultas** com rastreabilidade à origem e gera **documentação viva** (Markdown, HTML, diagramas) para os times antes de tocar no sistema de produção.

📄 **Documentação executiva (não-técnica):** [`docs/index.html`](docs/index.html) — publicável em GitHub Pages.
🔧 **Documentação técnica da API:** Swagger UI em `/docs` (ao subir o servidor).

---

## Por que este projeto existe

Pesquisa de mercado do TCC (consultorias e relatórios do setor) mostra que:

- **68–79%** dos projetos de modernização "big bang" **falham** (o caso TSB Bank/2018 custou £330M).
- **~75%** dos especialistas COBOL se aposentam na próxima década e meia — o conhecimento sai com eles.
- **~85%** dos líderes de TI dizem que o legado **trava o lançamento de novos produtos**.
- A causa-raiz mais citada: **ausência de documentação viva**.

O Módulo A ataca essa causa-raiz: transforma código legado em entendimento documentado e auditável, permitindo modernização incremental e segura (padrão **Strangler Fig**), sem "big bang".

---

## Princípios de arquitetura

| Princípio | Como se materializa | Prova |
|-----------|---------------------|-------|
| **Agnosticismo de linguagem** | O núcleo fala uma **Representação Intermediária Canônica (IR)**. COBOL é só o 1º adaptador; Delphi/RPG/Java entram como novos adaptadores sem tocar no núcleo. | Teste de arquitetura falha se o domínio importar COBOL/infra. |
| **Custo sob controle** | A extração de regras é um *port*. A PoC usa um interpretador **heurístico gratuito**; trocar por Claude/GPT (pago) é plugar outro adaptador. | Wiring em `config/container.py`. |
| **Rastreabilidade / auditoria** | Toda regra cita **arquivo + linhas** de origem. | Modelo de domínio + testes. |
| **Segurança por design** | Segredos/PII são **redigidos antes** de qualquer envio a um LLM. | `RegexSecretRedactor` + teste. |
| **Human-in-the-loop** | Cada regra nasce `pending`; um especialista aprova/rejeita/edita. | Endpoint `/rules/{id}/review`. |

### Arquitetura Hexagonal (Ports & Adapters)

```
        FastAPI (inbound)                     APPLICATION
             │                    ExtractRules (pipeline de casos de uso)
             ▼                                     │ usa apenas PORTS
   ┌─────────────────┐        ┌──────────────┬─────┴──────┬──────────────┐
   │   HTTP / REST   │        │LanguageProvider│RuleInterpreter│ArtifactRenderer│
   └─────────────────┘        └──────┬───────┴──────┬───────┴──────┬───────┘
                                      ▼              ▼              ▼
                            COBOL parser     Heurístico(grátis)   Mermaid + HTML
                            (ANTLR-like)      / Claude(pago)
                                      ▲
                        DOMAIN (núcleo puro, sem frameworks):
                        IR canônica · BusinessRule · RuleSet · Artifact
```

**Regra de dependência:** `domain` ← `application` ← `adapters`. O domínio e a aplicação não importam frameworks nem linguagens concretas (verificado em `tests/architecture/`).

---

## Metodologia: Spec-Driven Development (SDD)

Cada módulo percorre 4 fases, nesta ordem: **1) Especificação → 2) Revisão → 3) Testes (test-first) → 4) Implementação**. Nenhum código de produção é escrito antes de spec e testes. A especificação completa do Módulo A está versionada no plano de projeto.

---

## Estrutura do projeto

```
src/legacyaas/
├── domain/                     # núcleo puro (sem infra)
│   ├── model/                  # IR canônica, BusinessRule, RuleSet, Artifact, SourceProject
│   └── ports.py                # interfaces (Protocols): LanguageProvider, RuleInterpreter, ...
├── application/
│   ├── use_cases/extract_rules.py   # pipeline: parse → redação → IA → consolidação → render
│   └── errors.py
├── adapters/
│   ├── inbound/api/            # FastAPI (app, DTOs)
│   └── outbound/
│       ├── parsers/cobol/      # parser COBOL → IR
│       ├── rules/              # HeuristicRuleInterpreter (grátis)
│       ├── rendering/          # Mermaid + HTML + Composite
│       ├── security/           # RegexSecretRedactor (RNF3)
│       └── persistence/        # repositórios in-memory
└── config/container.py         # composition root (injeção de dependências)

tests/
├── architecture/   # fitness functions (provam o agnosticismo)
├── contracts/      # contrato reutilizável de LanguageProvider
├── domain/ application/ adapters/ api/
examples/           # demo CLI + fixtures COBOL + saídas geradas
```

---

## Como rodar

Pré-requisito: **Python ≥ 3.11**. Um ambiente virtual `.venv` já é usado no projeto.

**Instalar dependências:**
```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
./.venv/Scripts/python.exe -m pip install --no-deps -e .
```

As versões ficam travadas em `requirements.txt` (execução) e `requirements-dev.txt` (execução + testes). Ao mudar dependências no `pyproject.toml`, gere os dois de novo com [uv](https://docs.astral.sh/uv/):
```bash
uv pip compile pyproject.toml --universal -o requirements.txt
uv pip compile pyproject.toml --universal --extra dev -c requirements.txt -o requirements-dev.txt
```

**Rodar os testes e o lint (os mesmos do CI):**
```bash
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe -m ruff check .
```

**Demo CLI (mostra as regras e artefatos gerados, custo zero):**
```bash
PYTHONPATH=src PYTHONUTF8=1 ./.venv/Scripts/python.exe examples/demo_extract.py
```

**Subir a plataforma (API + Dashboard):**
```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -m uvicorn legacyaas.adapters.inbound.api.app:app --port 8055
```
- **Dashboard unificado (Módulo C):** `http://127.0.0.1:8055/`
- **Swagger (API A + B):** `http://127.0.0.1:8055/docs`

**Aplicar as migrações do banco** (SQLite local, se `DATABASE_URL` não estiver definida):
```bash
./.venv/Scripts/python.exe -m alembic upgrade head
```

Localmente, nenhuma configuração é necessária. As variáveis de produção, incluindo a senha de acesso, estão em `.env.example`.

Em produção, o app roda no contêiner do `Dockerfile`. O CI monta a imagem e confere se ela liga; não é preciso ter Docker no notebook.

---

## Referência da API (v1)

| Método | Rota | Descrição |
|--------|------|-----------|
| `POST` | `/api/v1/projects` | Cria projeto + upload de fontes (multipart) |
| `GET` | `/api/v1/projects/{id}` | Status do projeto |
| `POST` | `/api/v1/projects/{id}/extract` | Roda o pipeline de extração |
| `GET` | `/api/v1/projects/{id}/model` | IR canônica extraída |
| `GET` | `/api/v1/projects/{id}/rules?status=` | Regras extraídas (filtra por status) |
| `POST` | `/api/v1/rules/{id}/review` | Aprova / rejeita / edita uma regra |
| `GET` | `/api/v1/projects/{id}/artifacts` | Lista artefatos (doc, diagramas, HTML) |
| `GET` | `/api/v1/artifacts/{id}` | Baixa o conteúdo de um artefato |

Exemplo de ponta a ponta:
```bash
# 1) cria projeto com um COBOL
curl -X POST http://127.0.0.1:8055/api/v1/projects \
  -F "name=core-tarifas" -F "language_hint=cobol" \
  -F "files=@examples/fixtures/TARIFA.cbl;type=text/plain"
# 2) extrai (use o id retornado)
curl -X POST http://127.0.0.1:8055/api/v1/projects/<ID>/extract
# 3) lê as regras com citação de origem
curl http://127.0.0.1:8055/api/v1/projects/<ID>/rules
```

---

## Sobre custo

A PoC roda **100% gratuita e offline** — FastAPI, parser COBOL, heurística e renderização são todos locais. O **único** componente pago seria um adaptador de IA real (ex.: Claude), que implementa o mesmo port `RuleInterpreter` e permanece **desligado** por padrão. Ligá-lo é uma linha em `config/container.py`.

---

## Módulo B — APIs de Convivência (Strangler Fig)

Fachada de **convivência** que fica na frente do legado e roteia cada operação entre legado e implementação moderna, com **Shadowing** (roda ambos e compara) e **relatório de paridade** que recomenda o cutover só quando a equivalência é comprovada. Tudo local e gratuito — o legado é um port `LegacyBackend` com adaptador simulador.

| Método | Rota | Descrição |
|--------|------|-----------|
| `POST` | `/api/v1/operations` | Registra operação de convivência |
| `GET` | `/api/v1/operations` | Lista operações e estratégia |
| `PUT` | `/api/v1/operations/{id}/strategy` | Define estratégia (`legacy_only`/`modern_only`/`shadow`/`canary`) |
| `POST` | `/api/v1/operations/{id}/invoke` | Invoca a operação (roteada) |
| `GET` | `/api/v1/operations/{id}/parity` | Relatório de paridade + recomendação de cutover |
| `GET` | `/api/v1/operations/{id}/divergences` | Divergências registradas em shadow |

## Módulo C — Interface de Artefatos (Dashboard)

Dashboard unificado servido pelo próprio FastAPI em `/` (HTML server-rendered + JS vanilla, self-contained, tema claro/escuro). Mostra KPIs, as regras extraídas pelo Módulo A (com **Aprovar/Rejeitar**), os diagramas, e o painel de convivência do Módulo B (estratégia, **medidor de paridade**, recomendação de cutover, invocar). É um **inbound adapter puro**: não adiciona domínio nem aplicação — só reutiliza os casos de uso e endpoints REST de A e B.

## Roadmap

- [x] **Módulo A** — Motor de extração de regras
- [x] **Módulo B** — APIs de convivência (Shadowing / Strangler Fig)
- [x] **Módulo C** — Dashboard unificado (interface de artefatos)
- [ ] Adaptador de IA real (Claude) como upgrade plugável do Módulo A
- [ ] Conector real de mainframe como adaptador do `LegacyBackend`
- [ ] Persistência real (hoje in-memory) e autenticação

---

## Contexto acadêmico

TCC de MBA em Arquitetura de Soluções (FIAP). Público-alvo: executivos de TI/Finanças (CIOs, CFOs) e arquitetos/tech leads de instituições financeiras com sistemas legados críticos.
