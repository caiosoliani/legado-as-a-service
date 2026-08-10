"""Interpretador de regras heurístico — implementação GRATUITA do port RuleInterpreter.

Não usa IA: deriva regras de negócio por padrões determinísticos sobre o código
(COMPUTE → cálculo, IF → decisão, PERFORM → fluxo), sempre com citação de origem.
É a opção de custo zero para a PoC. O adaptador Claude (pago) implementará o
mesmo port e poderá substituí-lo sem tocar em nada além da composição.

Confiança fixa e moderada (0.5): sinaliza honestamente que é heurística, não IA.
"""

from __future__ import annotations

import re
from typing import Mapping

from legacyaas.domain.model.ir import CanonicalModel, SourceCitation
from legacyaas.domain.model.rules import BusinessRuleCandidate, RuleType

_COMPUTE = re.compile(r"\bCOMPUTE\s+([A-Z][A-Z0-9-]*)\s*=\s*(.+?)\.?\s*$", re.IGNORECASE)
_PERFORM = re.compile(r"\bPERFORM\s+([A-Z][A-Z0-9-]*)", re.IGNORECASE)
_IF = re.compile(r"\bIF\s+(.+?)(?:\s+THEN)?\s*$", re.IGNORECASE)

_CONFIDENCE = 0.5


class HeuristicRuleInterpreter:
    def interpret(
        self, model: CanonicalModel, sources: Mapping[str, str]
    ) -> list[BusinessRuleCandidate]:
        candidates: list[BusinessRuleCandidate] = []
        for filename, content in sources.items():
            for lineno, raw in enumerate(content.splitlines(), start=1):
                line = raw.strip()
                cite = SourceCitation(filename, lineno, lineno)

                compute = _COMPUTE.search(line)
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

                perform = _PERFORM.search(line)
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

                decision = _IF.search(line)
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
