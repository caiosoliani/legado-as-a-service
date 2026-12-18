"""Interpretador de regras heurístico — implementação GRATUITA do port RuleInterpreter.

Não usa IA: deriva regras de negócio por padrões determinísticos sobre o código
(COMPUTE → cálculo, IF → decisão, PERFORM → fluxo), sempre com citação de origem.
É a opção de custo zero para a PoC. O adaptador Claude (pago) implementará o
mesmo port e poderá substituí-lo sem tocar em nada além da composição.

Confiança fixa e moderada (0.5): sinaliza honestamente que é heurística, não IA.

Lê instruções lógicas, não linhas: uma fórmula ou condição escrita em várias
linhas vira uma regra só, citada da primeira à última linha. Comentários são
ignorados.
"""

from __future__ import annotations

import re
from typing import Mapping

from legacyaas.adapters.outbound.parsers.cobol.source_lines import statements
from legacyaas.domain.model.ir import CanonicalModel, SourceCitation
from legacyaas.domain.model.rules import BusinessRuleCandidate, RuleType

# Nomes COBOL podem começar por número (1300-COMPUTE-INTEREST), mas têm ao menos uma letra.
_NAME = r"(?=[A-Z0-9-]*[A-Z])[A-Z0-9][A-Z0-9-]*"
# Ancorado no início da instrução: a mesma palavra dentro de um texto entre aspas não conta.
_ELSE = r"^(?:ELSE\s+)?"
_COMPUTE = re.compile(rf"{_ELSE}COMPUTE\s+({_NAME})\s*=\s*(.+?)\.?\s*$", re.IGNORECASE)
_PERFORM = re.compile(rf"{_ELSE}PERFORM\s+({_NAME})", re.IGNORECASE)
_IF = re.compile(rf"{_ELSE}IF\s+(.+?)(?:\s+THEN)?\s*$", re.IGNORECASE)

_CONFIDENCE = 0.5


class HeuristicRuleInterpreter:
    def interpret(
        self, model: CanonicalModel, sources: Mapping[str, str]
    ) -> list[BusinessRuleCandidate]:
        candidates: list[BusinessRuleCandidate] = []
        for filename, content in sources.items():
            for stmt in statements(content):
                line = stmt.text
                cite = SourceCitation(filename, stmt.start_line, stmt.end_line)

                compute = _COMPUTE.match(line)
                if compute:
                    target, expr = compute.group(1).upper(), compute.group(2).strip()
                    candidates.append(
                        BusinessRuleCandidate(
                            statement=f"Calcula {target} como {expr}.",
                            rule_type=RuleType.CALCULATION,
                            citation=cite,
                            actions=(f"{target} = {expr}",),
                            confidence=_CONFIDENCE,
                        )
                    )
                    continue

                perform = _PERFORM.match(line)
                if perform:
                    target = perform.group(1).upper()
                    candidates.append(
                        BusinessRuleCandidate(
                            statement=f"O fluxo executa o procedimento {target}.",
                            rule_type=RuleType.FLOW,
                            citation=cite,
                            confidence=_CONFIDENCE,
                        )
                    )
                    continue

                decision = _IF.match(line)
                if decision:
                    condition = decision.group(1).strip()
                    candidates.append(
                        BusinessRuleCandidate(
                            statement=f"Decisão condicional: se {condition}.",
                            rule_type=RuleType.DECISION,
                            citation=cite,
                            conditions=(condition,),
                            confidence=_CONFIDENCE,
                        )
                    )
        return candidates
