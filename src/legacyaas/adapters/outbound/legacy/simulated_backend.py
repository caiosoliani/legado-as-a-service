"""Simulador do sistema legado (stand-in gratuito do mainframe/COBOL).

Implementa o port `LegacyBackend`. Reproduz o comportamento do COBOL para as
operações conhecidas — inclusive a semântica de arredondamento monetário
(2 casas, ROUND_HALF_UP, como um PIC S9(7)V99 com COMPUTE ROUNDED). Trocar por
um conector real de mainframe é fornecer outro adaptador do mesmo port.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Callable, Mapping

_MONEY = Decimal("0.01")


def _tarifa(request: Mapping[str, Any]) -> dict[str, Any]:
    base = Decimal(str(request["base"]))
    tarifa = (base * Decimal("1.05")).quantize(_MONEY, rounding=ROUND_HALF_UP)
    return {"tarifa": float(tarifa)}


class UnknownOperationError(Exception):
    def __init__(self, operation_id: str) -> None:
        super().__init__(f"operação desconhecida no legado: {operation_id}")


class SimulatedLegacyBackend:
    def __init__(self, handlers: dict[str, Callable[[Mapping[str, Any]], dict[str, Any]]] | None = None) -> None:
        self._handlers = handlers or {"calcular-tarifa": _tarifa}

    def invoke(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        handler = self._handlers.get(operation_id)
        if handler is None:
            raise UnknownOperationError(operation_id)
        return handler(request)
