"""Testes do adaptador COBOL (parser determinístico → IR canônica) — RF2/RNF4."""

from legacyaas.adapters.outbound.parsers.cobol.cobol_provider import CobolLanguageProvider
from legacyaas.domain.model.project import SourceFile, SourceProject

SAMPLE = """\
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
               MOVE 'NEGATIVO' TO WS-MSG
           END-IF.
           STOP RUN.
       CALC-TARIFA.
           COMPUTE WS-TARIFA = WS-BASE * 1.05.
"""


def _project() -> SourceProject:
    return SourceProject(name="tarifas", files=[SourceFile("TARIFA.cbl", SAMPLE)])


def _parse():
    return CobolLanguageProvider().parse(_project())


def test_supports_cobol_files() -> None:
    assert CobolLanguageProvider().supports(_project()) is True


def test_extracts_paragraphs_as_units() -> None:
    model = _parse()
    names = {u.name for u in model.units}
    assert "MAIN-PARA" in names
    assert "CALC-TARIFA" in names


def test_does_not_treat_end_if_as_paragraph() -> None:
    model = _parse()
    names = {u.name for u in model.units}
    assert "END-IF" not in names
    assert "STOP" not in names


def test_units_are_labeled_cobol() -> None:
    model = _parse()
    assert all(u.language == "cobol" for u in model.units)


def test_extracts_data_elements_with_canonical_types() -> None:
    model = _parse()
    by_name = {d.name: d for d in model.data_elements}
    assert by_name["WS-SALDO"].canonical_type == "decimal"
    assert by_name["WS-SALDO"].length == 9  # 7 inteiros + 2 decimais
    assert by_name["WS-NOME"].canonical_type == "string"
    assert by_name["WS-NOME"].length == 30


def test_extracts_perform_dependency() -> None:
    model = _parse()
    edges = {(d.source, d.target, d.kind) for d in model.dependencies}
    assert ("MAIN-PARA", "CALC-TARIFA", "perform") in edges


def test_citations_point_to_real_lines() -> None:
    model = _parse()
    saldo = next(d for d in model.data_elements if d.name == "WS-SALDO")
    assert saldo.origin is not None
    assert saldo.origin.unit == "TARIFA.cbl"
    assert saldo.origin.start_line == 5
