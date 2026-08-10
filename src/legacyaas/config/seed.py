"""Seed de demonstração — popula o dashboard (Módulo C) com dados de exemplo.

Cria um projeto COBOL, roda a extração do Módulo A e registra o resultado no
container, para que o dashboard abra já com conteúdo. Custo zero (offline).
"""

from __future__ import annotations

from legacyaas.config.container import Container
from legacyaas.domain.model.project import SourceFile, SourceProject

_DEMO_COBOL = """\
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


def seed_demo_project(container: Container) -> SourceProject:
    """Cria e extrai um projeto de exemplo. Retorna o projeto criado."""
    project = SourceProject(
        name="core-tarifas (demonstração)",
        files=[SourceFile("TARIFA.cbl", _DEMO_COBOL)],
        language_hint="cobol",
    )
    container.projects.save(project)
    result = container.extract_rules.execute(project.id)
    container.record_extraction(project.id, result)
    return project
