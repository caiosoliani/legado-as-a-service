"""Implementação MODERNA da operação 'calcular-tarifa'.

Escrita à mão e validada contra a regra extraída pelo Módulo A:
    "Calcula WS-TARIFA como WS-BASE * 1.05."  (rastreabilidade B→A, RNF2)

Reproduz fielmente a semântica monetária do legado (2 casas, ROUND_HALF_UP).
O shadow prova a paridade antes de qualquer cutover.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Mapping

_MONEY = Decimal("0.01")
_OPERATION = "calcular-tarifa"


class ModernTarifaImplementation:
    def invoke(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        if operation_id != _OPERATION:
            raise ValueError(f"esta implementação moderna só atende '{_OPERATION}'")
        base = Decimal(str(request["base"]))
        tarifa = (base * Decimal("1.05")).quantize(_MONEY, rounding=ROUND_HALF_UP)
        return {"tarifa": float(tarifa)}
