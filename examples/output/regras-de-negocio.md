# Documentação Funcional — Regras de Negócio

_3 regra(s) extraída(s): 0 aprovada(s), 3 pendente(s)._

## Cálculos

- **Calcula WS-TARIFA como WS-BASE * 1.05.** _(confiança 0.50, status: pending)_
  - Origem: `TARIFA.cbl` linhas 15–15

## Decisões

- **Decisão condicional: se WS-SALDO < 0.** _(confiança 0.50, status: pending)_
  - Origem: `TARIFA.cbl` linhas 10–10

## Fluxos

- **O fluxo executa o procedimento CALC-TARIFA.** _(confiança 0.50, status: pending)_
  - Origem: `TARIFA.cbl` linhas 9–9
