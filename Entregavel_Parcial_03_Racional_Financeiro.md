# Entregável Parcial 03 — Projeções Financeiras e Business Case
## Scionforge · Racional do modelo financeiro (3 anos)

> Documento de apoio à planilha `Entregavel_Parcial_03_Projecao_Financeira_Scionforge.xlsx`.
>
> ⚠️ **Versão pré-revisão.** Após o parecer externo, o racional foi revisto (impostos 8/14/17%, margem Ano 3 ~10%, uso do seed, CAC cheio, sensibilidade de churn e TIR/VPL). **A versão oficial e atualizada é o PDF** `Entregavel_Parcial_03_Racional_Financeiro.pdf`.
> Objetivo: explicar a lógica operacional por trás de cada premissa (células azuis/amarelas da aba **📋 Premissas**), de forma que as metas não pareçam "tiradas da cabeça", mas derivem de capacidade de vendas, mercado-alvo, churn e estrutura de custos.

---

## 1. Modelo de negócio e monetização

O Scionforge é uma **plataforma SaaS B2B de modernização de sistemas legados assistida por IA**, estruturada em **módulos especializados** (microsserviços): Módulo A — Extração de Regras de Negócio; Módulo B — APIs de Convivência (Strangler Fig); Módulo C — Interface/Dashboard de artefatos.

**Modelo escolhido: assinatura recorrente modular (SaaS).** Seguindo a recomendação da disciplina de focar em **um único modelo de vendas no início**, concentramos a monetização em recorrência, evitando complexidade operacional de múltiplos modelos. A recorrência é mapeada em duas linhas:

| Linha | O que é | Lógica de captura de valor |
|---|---|---|
| **Linha 1 — Plataforma Core** | Assinatura da plataforma (inclui o motor de extração — Módulo A) | Receita-base previsível por cliente; "porta de entrada" |
| **Linha 2 — Módulos add-on** | Módulos especializados contratados adicionalmente (tradução de código, convivência B, interface C) | Expansão de receita na base existente (upsell) — aumenta o ticket sem novo CAC |

**Segmento-alvo: mid-market** (empresas de médio porte com legado — bancos médios, cooperativas, seguradoras, varejo e integradores com sistemas COBOL/Delphi). Implica **ticket na casa de milhares de R$/mês** e **volume moderado de logos** (dezenas), em vez do volume alto/ticket baixo de um SaaS de PME em massa. Essa escolha é coerente com o público validado na pesquisa (CIOs/CFOs/arquitetos) e com um ciclo de venda técnico e consultivo.

---

## 2. Premissas de receita (o racional operacional)

### Linha 1 — Plataforma Core
| Premissa | Ano 1 | Ano 2 | Ano 3 | Justificativa |
|---|---|---|---|---|
| Ticket médio mensal (R$) | 4.000 | 5.000 | 6.000 | Preço baseado em **valor** (redução de risco e custo de modernização), não em custo. Reajuste anual + ancoragem de valor conforme casos de sucesso. Dentro da faixa mid-market (ACV R$48k–72k/ano). |
| Novos clientes/mês | 1 | 2 | 3 | **Amarra à capacidade de vendas:** Ano 1 = *founder-led sales* (ciclo longo, provas de conceito); Ano 2 = +1 vendedor dedicado; Ano 3 = equipe de vendas + inbound maduro. Crescimento de capacidade, não de otimismo. |
| Churn mensal | 2,0% | 1,5% | 1,0% | Contratos B2B com **alto custo de troca** (a plataforma fica acoplada ao core do cliente). Churn cai à medida que o produto amadurece e o Customer Success reduz o "balde furado". |

Resultado (coortes mensais da planilha): **~11 → ~31 → ~62 clientes ativos** ao fim de cada ano.

### Linha 2 — Módulos add-on
| Premissa | Ano 1 | Ano 2 | Ano 3 | Justificativa |
|---|---|---|---|---|
| Ticket add-on mensal (R$) | 1.500 | 2.000 | 2.500 | Pacote de módulos adicionais por cliente que adota expansão. |
| Clientes médios pagantes/ano | 3 | 12 | 25 | **Taxa de adoção (attach rate)** crescente: ~30% da base no Ano 1 subindo para ~40% no Ano 3, à medida que o catálogo de módulos amadurece. |

### Receita total projetada
| | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Receita Linha 1 | R$ 258.340 | R$ 1.255.759 | R$ 3.338.664 |
| Receita Linha 2 | R$ 54.000 | R$ 288.000 | R$ 750.000 |
| **Receita total** | **R$ 312.340** | **R$ 1.543.759** | **R$ 4.088.664** |
| Crescimento YoY | — | +394% | +165% |

> **Nota sobre o YoY elevado no Ano 2:** parte do salto é efeito do método da planilha, que calcula a receita do Ano 1 pela **média de clientes** (início do ano = 0), suprimindo a base inicial. O crescimento de *logos* (11→31) é modesto e realista; é o ticket médio e o attach de módulos que amplificam a receita. ARR do Ano 3 (R$ 4,1M) é compatível com uma trajetória Seed → Série A.

---

## 3. Estrutura de custos — CapEx vs. OpEx

### OpEx (custos operacionais mensais, R$)
| Categoria | Ano 1 | Ano 2 | Ano 3 | Observação |
|---|--:|--:|--:|---|
| 👥 Pessoal (salários + encargos ~30%) | 25.000 | 60.000 | 120.000 | Ano 1: 2 sócios + 1 dev. Ano 3: time de ~10 (eng, vendas, CS). |
| 📣 Marketing e aquisição | 3.000 | 8.000 | 15.000 | Conteúdo técnico, eventos de nicho, LinkedIn/ABM. |
| 🤝 Vendas e comissões | 2.000 | 6.000 | 12.000 | SDR/closer e comissionamento. |
| 🖥️ Tecnologia e infraestrutura | 4.000 | 10.000 | 20.000 | **Inclui o custo de inferência de IA/LLM** (Anthropic/Claude) — o principal custo variável de produto. Escala com o uso; mitigado pelo adaptador heurístico gratuito como padrão. |
| 🏢 Administrativo / G&A | 2.000 | 4.000 | 6.000 | Contador, jurídico, ferramentas de escritório. |
| **Total OpEx/mês** | **36.000** | **88.000** | **173.000** | |
| 🧾 Impostos sobre receita | 6% | 10% | 12% | Simples Nacional no início; migração para faixa/regime maior conforme o faturamento cresce. |

### CapEx (investimento inicial, Ano 1)
Desenvolvimento do MVP além do tempo dos sócios (R$ 40.000), lançamento/marca (R$ 10.000) e setup/jurídico (R$ 8.000) = **R$ 58.000**, concentrado no Ano 1.

### Margem bruta (COGS)
COGS % = **30% → 25% → 22%** (margem bruta **70% → 75% → 78%**). Custo direto por cliente (infra/inferência por atendimento, suporte) cai com ganho de escala, caching e uso do interpretador heurístico gratuito. Faixa coerente com benchmark SaaS (60–80%).

---

## 4. Investimento inicial e captação

Estratégia **capital-eficiente**: bootstrapping + captação faseada para financiar a escalada de time no Ano 3.

| Fonte | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Capital próprio dos sócios | R$ 100.000 | — | — |
| Captação externa | R$ 600.000 (pré-seed/anjo) | R$ 1.500.000 (seed) | — |

Total captado em 3 anos: **R$ 2,2M** para chegar a R$ 4,1M de ARR e a EBITDA positivo — uso eficiente de capital.

---

## 5. Resultados e indicadores de viabilidade

### DRE / Fluxo simplificado
| | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Receita total | R$ 312.340 | R$ 1.543.759 | R$ 4.088.664 |
| (–) COGS | (93.702) | (385.940) | (899.506) |
| **Lucro bruto** | 218.638 | 1.157.819 | 3.189.158 |
| (–) OpEx + impostos | (450.740) | (1.210.376) | (2.566.640) |
| **EBITDA** | **(232.102)** | **(52.557)** | **622.519** |
| EBITDA margin | −74,3% | −3,4% | **+15,2%** |
| Caixa final do ano | 409.898 | 1.857.341 | 2.479.859 |

- **Break-even operacional:** o EBITDA cruza o zero entre o Ano 2 e o Ano 3; o **Ano 3 é o primeiro ano operacionalmente lucrativo** (margem ~15%).
- **Burn rate (Ano 1):** ~R$ 19,3 mil/mês de queima operacional, coberta pelo capital próprio + pré-seed.
- **Runway (Ano 1):** ~21 meses — acima da zona de perigo (<12 meses), tempo confortável até a rodada seed. A partir do Ano 2, o caixa é robusto e o Ano 3 passa a ser **gerador de caixa**.

### KPIs para investidor (aba 🚀 Dashboard)
| Indicador | Ano 1 | Ano 2 | Ano 3 | Benchmark | Leitura |
|---|--:|--:|--:|---|---|
| MRR | R$ 26,0k | R$ 128,6k | R$ 340,7k | >R$80k Ano3 | ✅ |
| ARR | R$ 312k | R$ 1,54M | R$ 4,09M | >R$1M Ano3 | ✅ |
| Churn mensal | 2,0% | 1,5% | 1,0% | <3% B2B | ✅ |
| CAC | R$ 5.000 | R$ 7.000 | R$ 9.000 | < LTV/3 | ✅ |
| LTV | R$ 140k | R$ 250k | R$ 468k | — | — |
| **LTV/CAC** | 28x | 36x | 52x | >3x ok / >5x excelente | ✅ |
| Payback | ~1,8 m | ~1,9 m | ~1,9 m | <12m (ideal <6) | ✅ |
| Margem bruta | 70% | 75% | 78% | 60–80% | ✅ |
| EBITDA margin | −74% | −3% | +15% | >15% Ano3 | ✅ |
| Crescimento YoY | — | +394% | +165% | >80% Ano3 | ✅ |

**Duas ressalvas de honestidade intelectual (importantes no pitch):**
1. **Clientes ativos (62 no Ano 3) aparece como "🔴 Abaixo"** no dashboard porque o benchmark embutido (>300) é calibrado para SaaS de PME/alto volume. No nosso modelo **mid-market de alto ticket, o valor vem do ticket e do ARR por cliente, não do número de logos** — por isso o ARR supera R$1M com dezenas de clientes. É esperado e defensável.
2. **LTV/CAC muito alto (28–52x)** decorre da fórmula simplificada (LTV = ticket × margem ÷ churn), que assume vida do cliente = 1/churn. Com churn baixo, isso gera um **limite superior otimista**. Na prática, limitamos a leitura a um horizonte contratual realista; mesmo descontado, o índice permanece confortavelmente acima de 3x.

### TIR / TMA (leitura qualitativa)
A planilha-modelo não calcula TIR/VPL, mas o business case os sustenta qualitativamente: com EBITDA positivo já no Ano 3, payback de CAC inferior a 2 meses e geração de caixa crescente, o retorno esperado supera com folga uma **TMA** ancorada na Selic acrescida de prêmio de risco para startups em estágio inicial. *(Posso adicionar uma aba de TIR/VPL com fluxo de caixa livre e valor terminal, se desejar.)*

---

## 6. Como o Scionforge gera e captura valor de forma sustentável
- **Gera valor:** reduz drasticamente o risco, o custo e o prazo de modernizar sistemas legados críticos — dor cara e recorrente no mid-market com mainframe/COBOL.
- **Captura valor:** assinatura recorrente da plataforma (previsível) + expansão por módulos (upsell sem novo CAC), sustentada por **margem bruta alta (70–78%)** e **churn baixo**.
- **Sustentabilidade (anti-"balde furado"):** foco em Customer Success e entrega rápida de valor (o MVP já entrega regras estruturadas + doc viva + diagramas), o que segura o churn baixo e maximiza o LTV.

---

## 7. Limitações e próximos passos
- Horizonte de 3 anos (adequado para estágio MVP/Seed).
- Benchmarks do dashboard são referência de SaaS/Tech Brasil — ajustados qualitativamente ao perfil mid-market/alto-ticket (ver ressalvas).
- Premissas em células azuis/amarelas são facilmente ajustáveis: qualquer mudança recalcula toda a projeção automaticamente.
- Evoluções possíveis: aba de TIR/VPL; cenários (pessimista/base/otimista); detalhamento de headcount por função.
