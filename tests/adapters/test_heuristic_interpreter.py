"""Testes do interpretador heurístico (gratuito, offline) — alternativa sem custo à IA.

Prova que conseguimos extrair regras com rastreabilidade SEM chamar nenhum LLM,
mantendo a PoC 100% gratuita. O mesmo port `RuleInterpreter` aceitará, no futuro,
um adaptador Claude pago como upgrade plugável.
"""

from legacyaas.adapters.outbound.parsers.cobol.cobol_provider import CobolLanguageProvider
from legacyaas.adapters.outbound.rules.heuristic_interpreter import HeuristicRuleInterpreter
from legacyaas.domain.model.project import SourceFile, SourceProject
from legacyaas.domain.model.rules import RuleType
from legacyaas.domain.ports import RuleInterpreter

SAMPLE = """\
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM CALC-TARIFA.
           IF WS-SALDO < 0
               MOVE 'NEGATIVO' TO WS-MSG
           END-IF.
       CALC-TARIFA.
           COMPUTE WS-TARIFA = WS-BASE * 1.05.
"""


def _run():
    project = SourceProject(name="p", files=[SourceFile("TARIFA.cbl", SAMPLE)])
    model = CobolLanguageProvider().parse(project)
    return HeuristicRuleInterpreter().interpret(model, project.sources())


def test_satisfies_port() -> None:
    assert isinstance(HeuristicRuleInterpreter(), RuleInterpreter)


def test_extracts_calculation_from_compute() -> None:
    rules = _run()
    calc = [r for r in rules if r.rule_type is RuleType.CALCULATION]
    assert any("WS-TARIFA" in r.statement for r in calc)
    # citação aponta para a linha real do COMPUTE (linha 8 do SAMPLE).
    target = next(r for r in calc if "WS-TARIFA" in r.statement)
    assert target.citation.unit == "TARIFA.cbl"
    assert target.citation.start_line == 8


def test_extracts_decision_from_if() -> None:
    rules = _run()
    assert any(r.rule_type is RuleType.DECISION for r in rules)


def test_extracts_flow_from_perform() -> None:
    rules = _run()
    flow = [r for r in rules if r.rule_type is RuleType.FLOW]
    assert any("CALC-TARIFA" in r.statement for r in flow)


def test_all_candidates_have_traceability_and_confidence() -> None:
    rules = _run()
    assert rules  # não vazio
    for r in rules:
        assert r.citation.unit
        assert 0.0 < r.confidence <= 1.0
