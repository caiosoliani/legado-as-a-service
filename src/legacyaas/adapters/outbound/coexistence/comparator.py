"""Comparador tolerante de respostas (paridade matemática com o legado).

Compara dicts campo a campo. Números são comparados com uma tolerância mínima
(epsilon) para absorver ruído de ponto flutuante, mas ainda capturar divergências
reais (ex.: diferença de centavos). Retorna None quando equivalentes.
"""

from __future__ import annotations

from typing import Any, Mapping

_MISSING = object()


class TolerantResultComparator:
    def __init__(self, epsilon: float = 1e-9) -> None:
        self._epsilon = epsilon

    def compare(self, legacy: Mapping[str, Any], modern: Mapping[str, Any]) -> str | None:
        diffs: list[str] = []
        for key in sorted(set(legacy) | set(modern)):
            left = legacy.get(key, _MISSING)
            right = modern.get(key, _MISSING)
            if not self._equal(left, right):
                diffs.append(f"{key}: legado={left!r} moderno={right!r}")
        return "; ".join(diffs) if diffs else None

    def _equal(self, a: Any, b: Any) -> bool:
        if isinstance(a, bool) or isinstance(b, bool):
            return a == b
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return abs(a - b) <= self._epsilon
        return a == b
