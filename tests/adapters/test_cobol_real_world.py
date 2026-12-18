"""Casos achados ao rodar o motor no CardDemo (código COBOL público da AWS).

Cada teste reproduz um padrão comum em sistemas reais que o motor não tratava:
nomes de parágrafo que começam por número, instruções escritas em várias linhas
e comentários que contêm palavras de código.
"""

from legacyaas.adapters.outbound.parsers.cobol.cobol_provider import CobolLanguageProvider
from legacyaas.adapters.outbound.rules.heuristic_interpreter import HeuristicRuleInterpreter
from legacyaas.domain.model.project import SourceFile, SourceProject
from legacyaas.domain.model.rules import RuleType

# Formato fixo: colunas 1-6 de sequência, coluna 7 indicadora, código a partir da 8.
SAMPLE = """\
       PROCEDURE DIVISION.
       0000-MAIN.
           PERFORM 1300-COMPUTE-INTEREST.
           PERFORM 3 TIMES
               DISPLAY 'X'
           END-PERFORM.
      *    IF WS-COMENTARIO = 1 COMPUTE WS-NADA = 0
       1300-COMPUTE-INTEREST.
           COMPUTE WS-MONTHLY-INT
            = ( TRAN-CAT-BAL * DIS-INT-RATE) / 1200
           COMPUTE WS-TEMP-BAL = ACCT-CURR-CYC-CREDIT
                               - ACCT-CURR-CYC-DEBIT
                               + DALYTRAN-AMT
           IF ACCT-CURR-BAL <= ZEROS AND
              ACTIDINI NOT = SPACES
               MOVE 'Y' TO WS-ERR-FLG
           END-IF.
"""


def _project() -> SourceProject:
    return SourceProject(name="real", files=[SourceFile("CBACT04C.cbl", SAMPLE)])


def _rules():
    project = _project()
    model = CobolLanguageProvider().parse(project)
    return HeuristicRuleInterpreter().interpret(model, project.sources())


# ---------- parser ----------


def test_paragraph_names_may_start_with_a_digit() -> None:
    names = {u.name for u in CobolLanguageProvider().parse(_project()).units}
    assert {"0000-MAIN", "1300-COMPUTE-INTEREST"} <= names


def test_perform_to_numeric_paragraph_is_a_dependency() -> None:
    model = CobolLanguageProvider().parse(_project())
    edges = {(d.source, d.target) for d in model.dependencies}
    assert ("0000-MAIN", "1300-COMPUTE-INTEREST") in edges


def test_perform_n_times_is_not_a_dependency() -> None:
    model = CobolLanguageProvider().parse(_project())
    assert "3" not in {d.target for d in model.dependencies}


# ---------- interpretador ----------


def _one(rules, rule_type, text):
    found = [r for r in rules if r.rule_type is rule_type and text in r.statement]
    assert len(found) == 1, [r.statement for r in rules]
    return found[0]


def test_compute_split_before_equals_keeps_the_whole_formula() -> None:
    rule = _one(_rules(), RuleType.CALCULATION, "WS-MONTHLY-INT")
    assert "( TRAN-CAT-BAL * DIS-INT-RATE) / 1200" in rule.statement
    assert (rule.citation.start_line, rule.citation.end_line) == (9, 10)


def test_compute_continued_on_next_lines_keeps_every_term() -> None:
    rule = _one(_rules(), RuleType.CALCULATION, "WS-TEMP-BAL")
    for term in ("ACCT-CURR-CYC-CREDIT", "- ACCT-CURR-CYC-DEBIT", "+ DALYTRAN-AMT"):
        assert term in rule.statement
    assert (rule.citation.start_line, rule.citation.end_line) == (11, 13)


def test_if_condition_continued_on_next_line_is_joined() -> None:
    rule = _one(_rules(), RuleType.DECISION, "ACCT-CURR-BAL")
    assert "ACTIDINI NOT = SPACES" in rule.statement
    assert "MOVE" not in rule.statement
    assert (rule.citation.start_line, rule.citation.end_line) == (14, 15)


def test_perform_to_numeric_paragraph_is_a_flow_rule() -> None:
    _one(_rules(), RuleType.FLOW, "1300-COMPUTE-INTEREST")


def test_comment_lines_never_become_rules() -> None:
    assert not any("WS-COMENTARIO" in r.statement or "WS-NADA" in r.statement for r in _rules())


LITERALS = """\
       PROCEDURE DIVISION.
       2000-EDIT.
           MOVE
                'CARD ID FILTER,IF SUPPLIED MUST BE A 16 DIGIT NUMBER'
                                TO WS-ERROR-MSG
           IF WS-A = 1
               CONTINUE
           ELSE IF WS-B = 2
               PERFORM 9000-LOG
           END-IF.
"""


def _literal_rules():
    project = SourceProject(name="lit", files=[SourceFile("COCRDLIC.cbl", LITERALS)])
    model = CobolLanguageProvider().parse(project)
    return HeuristicRuleInterpreter().interpret(model, project.sources())


def test_words_inside_string_literals_never_become_rules() -> None:
    assert not any("SUPPLIED" in r.statement for r in _literal_rules())


def test_else_if_and_nested_perform_are_still_read() -> None:
    rules = _literal_rules()
    decisions = {r.statement for r in rules if r.rule_type is RuleType.DECISION}
    assert decisions == {"Decisão condicional: se WS-A = 1.", "Decisão condicional: se WS-B = 2."}
    _one(rules, RuleType.FLOW, "9000-LOG")
