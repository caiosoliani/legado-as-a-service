"""Demonstração do pipeline ExtrairRegras ponta a ponta — 100% GRATUITO.

Usa os adaptadores REAIS e de custo zero: parser COBOL determinístico +
interpretador heurístico (sem IA). Nenhuma chave de API, nenhuma chamada de rede.
O adaptador Claude (pago) entraria como upgrade plugável no mesmo port.

Rode com:  ./.venv/Scripts/python.exe examples/demo_extract.py
"""

from __future__ import annotations

from legacyaas.adapters.outbound.parsers.cobol.cobol_provider import CobolLanguageProvider
from legacyaas.adapters.outbound.persistence.memory import (
    InMemoryProjectRepository,
    InMemoryRuleSetRepository,
)
from legacyaas.adapters.outbound.rendering.mermaid_renderer import MermaidRenderer
from legacyaas.adapters.outbound.rules.heuristic_interpreter import HeuristicRuleInterpreter
from legacyaas.adapters.outbound.security.regex_redactor import RegexSecretRedactor
from legacyaas.application.use_cases.extract_rules import ExtractRules
from legacyaas.domain.model.project import SourceFile, SourceProject

COBOL = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. TARIFA.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-SALDO      PIC S9(7)V99.
       01 WS-NOME       PIC X(30).
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM CALC-TARIFA.
           IF WS-SALDO < 0
               MOVE 'SALDO NEGATIVO' TO WS-MSG
           END-IF.
           STOP RUN.
       CALC-TARIFA.
           COMPUTE WS-TARIFA = WS-BASE * 1.05.
"""


def main() -> None:
    projects = InMemoryProjectRepository()
    project = SourceProject(name="core-tarifas", files=[SourceFile("TARIFA.cbl", COBOL)])
    projects.save(project)

    # Composição: TODOS os adaptadores são reais e gratuitos.
    use_case = ExtractRules(
        projects=projects,
        rule_sets=InMemoryRuleSetRepository(),
        language_provider=CobolLanguageProvider(),
        redactor=RegexSecretRedactor(),
        interpreter=HeuristicRuleInterpreter(),
        renderer=MermaidRenderer(),
    )

    result = use_case.execute(project.id)

    print(f"Status final do projeto: {projects.get(project.id).status.value}")
    print(f"Regras extraídas: {len(result.rule_set.rules)}\n")
    for artifact in result.artifacts:
        print("=" * 70)
        print(f"ARTEFATO: {artifact.kind.value}  ({artifact.fmt.value})  -> {artifact.filename}")
        print("=" * 70)
        print(artifact.content)


if __name__ == "__main__":
    main()
