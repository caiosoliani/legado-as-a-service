"""Entidades e value objects do contexto de Convivência."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class RoutingKind(str, Enum):
    LEGACY_ONLY = "legacy_only"
    MODERN_ONLY = "modern_only"
    SHADOW = "shadow"
    CANARY = "canary"


class Backend(str, Enum):
    LEGACY = "legacy"
    MODERN = "modern"


class Recommendation(str, Enum):
    INSUFFICIENT_DATA = "insufficient_data"
    CUTOVER_SAFE = "cutover_safe"
    HOLD = "hold"


@dataclass(frozen=True)
class RoutingStrategy:
    """Como o tráfego de uma operação é roteado entre legado e moderno."""

    kind: RoutingKind
    canary_percent: int = 0

    def __post_init__(self) -> None:
        if self.kind is RoutingKind.CANARY and not 0 <= self.canary_percent <= 100:
            raise ValueError("canary_percent deve estar em [0, 100]")

    @classmethod
    def legacy_only(cls) -> "RoutingStrategy":
        return cls(RoutingKind.LEGACY_ONLY)

    @classmethod
    def modern_only(cls) -> "RoutingStrategy":
        return cls(RoutingKind.MODERN_ONLY)

    @classmethod
    def shadow(cls) -> "RoutingStrategy":
        return cls(RoutingKind.SHADOW)

    @classmethod
    def canary(cls, percent: int) -> "RoutingStrategy":
        return cls(RoutingKind.CANARY, percent)


@dataclass
class Operation:
    """Capacidade exposta pela fachada de convivência (ex.: 'calcular-tarifa')."""

    id: str
    description: str
    rule_refs: tuple[str, ...] = ()  # rastreabilidade às regras do Módulo A (RNF2)
    strategy: RoutingStrategy = field(default_factory=RoutingStrategy.legacy_only)

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValueError("Operation.id não pode ser vazio")

    def set_strategy(self, strategy: RoutingStrategy) -> None:
        self.strategy = strategy


@dataclass(frozen=True)
class Divergence:
    """Discordância detectada em shadow entre legado e moderno (RF4)."""

    operation_id: str
    request: Mapping[str, Any]
    legacy_response: Mapping[str, Any]
    modern_response: Mapping[str, Any] | None
    detail: str


@dataclass(frozen=True)
class ExecutionOutcome:
    """Resultado de uma invocação roteada."""

    operation_id: str
    served_by: Backend
    response: Mapping[str, Any]
    modern_response: Mapping[str, Any] | None = None
    divergence: Divergence | None = None


@dataclass(frozen=True)
class ParityReport:
    """Evidência de equivalência acumulada de uma operação (RF6)."""

    operation_id: str
    total: int
    divergences: int
    threshold: int

    @property
    def parity_rate(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.total - self.divergences) / self.total

    @property
    def recommendation(self) -> Recommendation:
        if self.total < self.threshold:
            return Recommendation.INSUFFICIENT_DATA
        if self.divergences == 0:
            return Recommendation.CUTOVER_SAFE
        return Recommendation.HOLD
