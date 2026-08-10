"""Redator de segredos/PII baseado em regex (RNF3).

Primeira linha de defesa: remove e-mails, CPF, números de cartão e atribuições
de segredo antes de enviar qualquer trecho ao LLM. É uma heurística conservadora
(um MVP); versões futuras podem somar entropy-check e detecção contextual.
"""

from __future__ import annotations

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_CARD = re.compile(r"\b\d{13,16}\b")
_SECRET_KV = re.compile(
    r"(?i)(password|senha|secret|token|api[_-]?key)"  # 1: chave sensível
    r"(\s*(?:=|:|value)\s*)"  # 2: separador (inclui COBOL VALUE)
    r"(['\"]?)"  # 3: aspa opcional
    r"([^\s'\"]+)"  # 4: valor a mascarar
    r"(\3)",  # 5: aspa de fechamento (igual à 3)
)


def _mask_secret(match: re.Match[str]) -> str:
    return f"{match.group(1)}{match.group(2)}{match.group(3)}[REDACTED_SECRET]{match.group(5)}"


class RegexSecretRedactor:
    def redact(self, text: str) -> str:
        out = _SECRET_KV.sub(_mask_secret, text)
        out = _EMAIL.sub("[REDACTED_EMAIL]", out)
        out = _CPF.sub("[REDACTED_CPF]", out)
        out = _CARD.sub("[REDACTED_CARD]", out)
        return out
