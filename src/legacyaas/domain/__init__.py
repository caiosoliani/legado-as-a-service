"""Camada de domínio (núcleo Clean Architecture).

REGRA DE DEPENDÊNCIA (RNF1/RNF6): nada aqui pode importar frameworks,
infraestrutura ou adaptadores. O domínio não conhece COBOL, FastAPI ou
Anthropic — apenas conceitos de negócio independentes de linguagem legada.
Essa regra é verificada automaticamente por tests/architecture/.
"""
