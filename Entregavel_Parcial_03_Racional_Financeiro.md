# Entregável Parcial 03 — Projeções Financeiras e Business Case
## Scionforge · Racional do modelo financeiro (3 anos + extensão até o Ano 5)

> Documento de apoio à planilha `Entregavel_Parcial_03_Projecao_Financeira_Scionforge.xlsx`. Todos os números foram lidos da planilha calculada.
> Objetivo: explicar a lógica operacional por trás de cada premissa (células azuis/amarelas da aba **📋 Premissas**), de forma que as metas não pareçam "tiradas da cabeça", mas derivem de funil comercial, mercado-alvo, churn e estrutura de custos. O racional completo também está nas abas 🧭, 👤, 🎯, ✅ e 📈 da planilha.

---

## 1. Modelo de negócio e monetização

O Scionforge é uma **plataforma B2B de modernização de sistemas legados assistida por IA**, com núcleo agnóstico de linguagem, organizada em **módulos especializados**: Módulo A — Extração de Regras de Negócio; Módulo B — APIs de Convivência (Strangler Fig); Módulo C — painel de artefatos. O MVP dos três módulos já funciona.

**Modelo escolhido: um único modelo de monetização, a assinatura recorrente.** Seguindo a recomendação da disciplina de focar em **um único modelo de vendas no início**, a assinatura é vendida em duas modalidades de entrega, que correspondem às duas linhas de receita da planilha:

| Linha | O que é | Lógica de captura de valor |
|---|---|---|
| **Linha 1 — Middle (SaaS)** | Assinatura da plataforma em nuvem, nos planos Core (Módulo A) e Completo (Módulos A + B + C) | Receita-base previsível; entrada rápida via PoC; upsell para o plano Completo |
| **Linha 2 — Enterprise (implantação privada)** | A mesma assinatura, rodando on-premise ou em nuvem dedicada do cliente | Atende quem não pode enviar código-fonte a um SaaS; ticket cerca de 4x maior |

**Segmentos-alvo (personas):** P1 Head de TI de empresas **Middle** (seguradoras, cooperativas centrais, financeiras, indústria e varejo com legado em COBOL/Delphi/VB) e P2 CIO de bancos e seguradoras **Enterprise** com mainframe. P3 CFO é o patrocinador econômico e P4 Arquiteta de soluções é a usuária.

### Mercado endereçável (TAM · SAM · SOM)
| Recorte | Compradores | Valor (R$/ano) |
|---|--:|--:|
| TAM — Brasil | 21.904 | R$ 1.353.667.200 |
| SAM — Middle | 2.297 | R$ 141.974.376 |
| SAM — Enterprise | 45 | R$ 10.638.000 |
| SOM — Middle (Ano 3 / Ano 5) | 1,7% / 3,9% do SAM | — |
| SOM — Enterprise (Ano 3 / Ano 5) | 7,8% / 13,3% do SAM | — |

> Fontes: BCB (Panorama do SNCC, dez/2025), SUSEP (mar/2026) e IBGE (CEMPRE). As 742 cooperativas singulares ficam fora, porque quem compra é a central.

---

## 2. Premissas de receita (o racional operacional)

### Linha 1 — Middle (SaaS)
| Premissa | Ano 1 | Ano 2 | Ano 3 | Justificativa |
|---|--:|--:|--:|---|
| Ticket médio mensal (ponderado) | R$ 4.500 | R$ 4.800 | R$ 5.150 | Planos Core e Completo, reajuste só pelo IPCA e migração para o Completo (ver tabela abaixo). |
| Novos clientes/mês | 0,50 | 1,25 | 2,00 | Funil: leads (4, 9, 13) × PoC (30%, 30%, 33%) × fechamento (42%, 46%, 47%). Ano 1 só o CEO vende; depois entram executivos de contas, pré-vendas e SDR. |
| Churn mensal | 2,0% | 1,5% | 1,2% | Contratos anuais com alto custo de troca: a convivência roda em produção e a documentação é mantida viva. |

Resultado (coortes mensais da planilha): **5,4 → 18,3 → 38,3 clientes ativos** ao fim de cada ano.

### Ticket Middle — média ponderada
| Componente | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Plano Core (R$/mês) | R$ 3.800 | R$ 3.976 | R$ 4.159 |
| Plano Completo (R$/mês) | R$ 5.900 | R$ 6.173 | R$ 6.458 |
| % da base no plano Completo | 33,3% | 37,6% | 43,2% |
| **Ticket ponderado** | **R$ 4.500** | **R$ 4.802** | **R$ 5.152** |

> Preços reajustados só pelo IPCA (4,62%). O ticket cresce cerca de 7% ao ano pela migração para o plano Completo, não por reajuste de 20–25% sobre contratos antigos.

### Linha 2 — Enterprise (implantação privada)
| Premissa | Ano 1 | Ano 2 | Ano 3 | Justificativa |
|---|--:|--:|--:|---|
| Ticket mensal | R$ 18.000 | R$ 18.800 | R$ 19.700 | Código não sai da infraestrutura do cliente; reajuste pelo IPCA; taxa de implantação não modelada. |
| Clientes médios pagantes/ano | 0,0 | 1,5 | 3,5 | Ciclo de 9–12 meses: nenhum contrato no Ano 1. |

### Receita total projetada
|  | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Receita Linha 1 — Middle | R$ 145.316 | R$ 527.377 | R$ 1.184.080 |
| Receita Linha 2 — Enterprise | R$ 0 | R$ 338.400 | R$ 827.400 |
| **Receita total** | **R$ 145.316** | **R$ 865.777** | **R$ 2.011.480** |
| Crescimento YoY | — | +496% | +132% |

> **Nota sobre a fórmula de receita do modelo:** a dica da célula F12 fala em média entre clientes do início e do fim do ano, mas a fórmula do modelo FIAP usa **clientes do fim do ano ÷ 2** nos três anos, o que é mais conservador. O grupo manteve a fórmula do professor e calibrou as premissas sobre ela.

---

## 3. Estrutura de custos — CapEx vs. OpEx

### OpEx (custos operacionais mensais, R$)
| Categoria | Ano 1 | Ano 2 | Ano 3 | Observação |
|---|--:|--:|--:|---|
| 👥 Pessoal (produto, engenharia, CS) | 16.050 | 31.550 | 51.100 | Soma exata do headcount por função (tabela abaixo). |
| 📣 Marketing e aquisição | 5.000 | 9.000 | 13.000 | Conteúdo técnico, ABM e eventos do setor. Inclui o lançamento do Ano 1. |
| 🤝 Vendas e comissões | 10.000 | 40.500 | 62.250 | Time comercial, comissões e PoCs: o CAC da planilha já é o CAC cheio. |
| 🖥️ Tecnologia e infraestrutura | 3.000 | 6.000 | 9.000 | Custo fixo de plataforma; a inferência de IA por cliente está no COGS. |
| 🏢 Administrativo / G&A | 2.700 | 3.500 | 5.000 | Contador, jurídico, escritório. Inclui a abertura da empresa no Ano 1. |
| **Total OpEx/mês** | **36.750** | **90.550** | **140.350** |  |
| 🧾 Impostos sobre receita | 6,0% | 11,9% | 14,8% | Simples Nacional, Anexo III, calculado sobre a receita da planilha. Fator R: 182% / 90% / 61%. |

### Headcount por função
| Função | Ano 1 | Ano 2 | Ano 3 | Linha |
|---|--:|--:|--:|---|
| CTO (sócio) — pró-labore | 1 | 1 | 1 | Pessoal |
| Engenheiro(a) de software pleno (legado + IA) | 1 | 1 | 2 | Pessoal |
| Engenheiro(a) sênior especialista em legado (COBOL/mainframe) | 0 | 1 | 1 | Pessoal |
| Analista de Customer Success / implantação | 0 | 0 | 1 | Pessoal |
| CEO (sócio) — founder-led sales — pró-labore | 1 | 1 | 1 | Vendas |
| Executivo(a) de contas | 0 | 1 | 2 | Vendas |
| Arquiteto(a) de pré-vendas | 0 | 1 | 1 | Vendas |
| SDR (pré-vendas de prospecção) | 0 | 0 | 1 | Vendas |

> Custo = salário bruto × fator de encargos de 1,5 (CLT no Simples, Anexo III); pró-labore dos sócios com fator 1,0. Salários de referência a validar.

### CapEx
Só desenvolvimento de software capitalizável (CPC 04): R$ 40.000 no Ano 1 (MVP) e R$ 120.000 + R$ 100.000 nos Anos 2–3 (implantação privada e novos módulos, por squad contratado). Time, marketing, lançamento e abertura da empresa estão no OpEx.

### Margem bruta (COGS)
COGS % = **30% → 27% → 24%** (margem bruta **70% → 73% → 76%**). O COGS reúne inferência de IA, hospedagem por cliente e suporte de implantação, e cai com escala, cache e o interpretador heurístico gratuito.

---

## 4. Investimento, captação e uso dos recursos

| Fonte | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Capital próprio dos sócios | R$ 100.000 | — | — |
| Pré-seed (investimento-anjo, LC 155) | R$ 700.000 | — | — |
| Seed (mútuo conversível) | — | R$ 1.500.000 | — |

Captação externa total: **R$ 2,20M**. Termos: pré-seed por 20% (pós-money de R$ 3,5M) e seed por 25% (pós-money de R$ 6M). Os instrumentos não tornam o investidor sócio, então a empresa pode seguir no Simples.

**Uso do seed:**
- Cobrir o EBITDA negativo dos Anos 2 e 3 (OpEx): **R$ 1.010.784**
- Desenvolvimento capitalizável (Capex): **R$ 220.000**
- Reserva ao fim do Ano 3: **R$ 269.216**

---

## 5. Resultados e indicadores de viabilidade

### DRE / Fluxo simplificado
|  | Ano 1 | Ano 2 | Ano 3 |
|---|--:|--:|--:|
| Receita total | R$ 145.316 | R$ 865.777 | R$ 2.011.480 |
| (–) COGS | (43.595) | (233.760) | (482.755) |
| **Lucro bruto** | 101.721 | 632.017 | 1.528.725 |
| (–) OpEx + impostos | (449.719) | (1.189.627) | (1.981.899) |
| **EBITDA** | **(347.998)** | **(557.610)** | **(453.174)** |
| EBITDA margin | -239,5% | -64,4% | -22,5% |
| Caixa final do ano | 412.002 | 1.234.392 | 681.218 |

- **Break-even operacional:** EBITDA negativo nos Anos 1–3 (fase de investimento); primeiro ano positivo: **Ano 4**.
- **Burn rate (Ano 1):** ~R$ 29.000/mês, coberto por capital próprio e pré-seed.
- **Runway:** 14 meses / 27 meses / 18 meses nos Anos 1–3. Menor caixa de fim de ano até o Ano 5: R$ 412.002.

### Projeção estendida até o Ano 5 (aba 📈)
|  | Ano 1 | Ano 2 | Ano 3 | Ano 4 | Ano 5 |
|---|--:|--:|--:|--:|--:|
| Receita total | R$ 145,3k | R$ 865,8k | R$ 2,01M | R$ 3,51M | R$ 4,70M |
| EBITDA | -R$ 348,0k | -R$ 557,6k | -R$ 453,2k | R$ 99,1k | R$ 328,7k |
| Margem EBITDA | -239,5% | -64,4% | -22,5% | +2,8% | +7,0% |
| Caixa final | R$ 412,0k | R$ 1,23M | R$ 681,2k | R$ 700,3k | R$ 949,0k |

### KPIs para investidor (aba 🚀 Dashboard)
| Indicador | Ano 1 | Ano 2 | Ano 3 | Benchmark |
|---|--:|--:|--:|---|
| MRR (média do período) | R$ 12,1k | R$ 72,1k | R$ 167,6k | >R$80k Ano 3 |
| ARR (receita anual) | R$ 145,3k | R$ 865,8k | R$ 2,01M | >R$1M Ano 3 |
| ARR de saída (run-rate, fim do Ano 5) | — | — | R$ 7,85M | base do valor terminal |
| Churn mensal | 2,0% | 1,5% | 1,2% | <3% B2B |
| CAC cheio | R$ 30,0k | R$ 39,6k | R$ 37,6k | < LTV/3 |
| LTV | R$ 157,5k | R$ 233,6k | R$ 326,2k | — |
| **LTV/CAC** | 5,2x | 5,9x | 8,7x | >3x ok / >5x excelente |
| Payback do CAC | ~9,5 m | ~11,3 m | ~9,6 m | <12m |
| Margem bruta | 70% | 73% | 76% | 60–80% |
| EBITDA margin | -239% | -64% | -23% | >15% Ano 3 |
| Crescimento YoY | — | +496% | +132% | >80% Ano 3 |

### Cenários (Anos 1 a 3)
| Cenário | Receita Ano 3 | EBITDA Ano 3 | Caixa final Ano 3 |
|---|--:|--:|--:|
| Pessimista | R$ 1,12M | -R$ 996,5k | -R$ 126,4k |
| Base | R$ 2,01M | -R$ 453,2k | R$ 681,2k |
| Otimista | R$ 2,73M | -R$ 12,0k | R$ 1,34M |

> No pessimista o caixa se esgota antes do fim do Ano 3. O plano de contingência é segurar as contratações comerciais do Ano 3 ou antecipar uma ponte de captação.

**Ressalvas de honestidade intelectual:**
1. **Clientes ativos (38 no Ano 3)** aparecem como "🔴 Abaixo" no dashboard: o benchmark (>300) é calibrado para SaaS de PME. No modelo de alto ticket, o valor vem do ARR por cliente.
2. **O Dashboard do Ano 3 mostra EBITDA negativo**, o que é esperado na fase de investimento. O break-even vem no Ano 4.

### TIR / VPL (horizonte de 5 anos, com valor terminal)
Aportes no início de cada ano; saída no fim do Ano 5 = caixa (R$ 949,0k) + **3x o ARR de saída** (R$ 7,85M). TMA de **40%** = Selic 13,75% + prêmio de risco de 26,25%.

| Retorno | TIR (a.a.) | VPL à TMA | Supera a TMA? |
|---|--:|--:|:--:|
| Capital aportado (100% do equity) | 71% | R$ 2,69M | Sim |
| Investidor do seed (25%) | 42% | R$ 67,7k | Sim |
| Investidor do pré-seed (20%, diluído) | 39% | -R$ 16,5k | Não |

| Sensibilidade ao múltiplo de saída | 2x | 3x | 5x |
|---|--:|--:|--:|
| TIR do capital aportado | 57% | 71% | 91% |
| TIR do investidor do seed | 29% | 42% | 61% |

> Cerca de 96% do valor de saída vem do valor terminal. O múltiplo mínimo para o seed atingir a TMA é **2,8x**.

---

## 6. Como o Scionforge gera e captura valor de forma sustentável
- **Gera valor:** reduz risco, custo e prazo de modernizar sistemas legados críticos. Dores da pesquisa do Entregável 1: de 68% a 79% dos projetos de modernização falham; especialistas em COBOL estão se aposentando.
- **Captura valor:** uma única assinatura recorrente em duas modalidades (SaaS Middle e implantação privada Enterprise), com upsell para o plano Completo e margem bruta de 70–76%.
- **Sustentabilidade (anti-"balde furado"):** a convivência (Módulo B) roda em produção e a documentação é mantida viva, o que segura o churn. Customer Success dedicado a partir do Ano 3.
- **Ligação premissa → proposta de valor:** detalhada na aba 🧭 da planilha.

---

## 7. Limitações e próximos passos
- Horizonte de 3 anos no modelo FIAP, estendido até o Ano 5 na aba 📈 para mostrar o break-even.
- Estimativas a validar: contagens do TAM sinalizadas como estimativa e salários do headcount.
- Regime tributário a confirmar com contador (investimento-anjo e mútuo conversível; ISS fora do DAS acima de R$ 3,6M).
- Validar a proposta de valor com PoCs em clientes reais.
- Premissas em células azuis: qualquer mudança recalcula a projeção, os cenários e a TIR.
