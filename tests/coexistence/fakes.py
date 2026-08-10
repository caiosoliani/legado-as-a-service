"""Implementações modernas fake para exercitar shadow/paridade."""

from __future__ import annotations

from typing import Any, Mapping


class DivergentModern:
    """Retorna sempre um valor errado — força divergência em shadow."""

    def invoke(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        return {"tarifa": 999.0}


class FailingModern:
    """Lança exceção — o shadow deve sobreviver e registrar a divergência."""

    def invoke(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        raise RuntimeError("falha simulada no moderno")
