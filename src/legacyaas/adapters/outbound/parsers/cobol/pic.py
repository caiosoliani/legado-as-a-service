"""Tradução de cláusulas PIC de COBOL para o tipo canônico da IR.

Isolar isto num módulo próprio deixa o parser mais limpo e o mapeamento testável.
"""

from __future__ import annotations

import re

_POSITION = re.compile(r"([9XA])(?:\((\d+)\))?")


def _count_positions(pic: str, letter: str) -> int:
    total = 0
    for match in _POSITION.finditer(pic):
        if match.group(1) == letter:
            total += int(match.group(2)) if match.group(2) else 1
    return total


def pic_to_canonical(pic: str) -> tuple[str, int]:
    """Retorna (tipo_canonico, tamanho) a partir de uma cláusula PIC.

    Exemplos:
        S9(7)V99 -> ("decimal", 9)   # 7 inteiros + 2 decimais
        X(30)    -> ("string", 30)
        9(5)     -> ("integer", 5)
    """
    normalized = pic.upper().rstrip(".")
    if "X" in normalized or "A" in normalized:
        return "string", _count_positions(normalized, "X") + _count_positions(normalized, "A")
    digits = _count_positions(normalized, "9")
    if "V" in normalized:
        return "decimal", digits
    return "integer", digits
