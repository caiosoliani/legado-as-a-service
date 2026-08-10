"""Router REST do Módulo B (Convivência) — montado no mesmo app do Módulo A."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel

from legacyaas.application.errors import OperationNotFound
from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.domain.coexistence.models import (
    Divergence,
    ExecutionOutcome,
    Operation,
    ParityReport,
    RoutingKind,
    RoutingStrategy,
)


class StrategyDTO(BaseModel):
    kind: RoutingKind
    canary_percent: int = 0

    def to_domain(self) -> RoutingStrategy:
        return RoutingStrategy(kind=self.kind, canary_percent=self.canary_percent)

    @classmethod
    def from_domain(cls, s: RoutingStrategy) -> "StrategyDTO":
        return cls(kind=s.kind, canary_percent=s.canary_percent)


class RegisterOperationDTO(BaseModel):
    id: str
    description: str
    rule_refs: list[str] = []


class OperationDTO(BaseModel):
    id: str
    description: str
    rule_refs: list[str]
    strategy: StrategyDTO

    @classmethod
    def from_domain(cls, op: Operation) -> "OperationDTO":
        return cls(
            id=op.id,
            description=op.description,
            rule_refs=list(op.rule_refs),
            strategy=StrategyDTO.from_domain(op.strategy),
        )


class DivergenceDTO(BaseModel):
    operation_id: str
    request: dict[str, Any]
    legacy_response: dict[str, Any]
    modern_response: dict[str, Any] | None
    detail: str

    @classmethod
    def from_domain(cls, d: Divergence) -> "DivergenceDTO":
        return cls(
            operation_id=d.operation_id,
            request=dict(d.request),
            legacy_response=dict(d.legacy_response),
            modern_response=dict(d.modern_response) if d.modern_response is not None else None,
            detail=d.detail,
        )


class OutcomeDTO(BaseModel):
    operation_id: str
    served_by: str
    response: dict[str, Any]
    modern_response: dict[str, Any] | None
    divergence: DivergenceDTO | None

    @classmethod
    def from_domain(cls, o: ExecutionOutcome) -> "OutcomeDTO":
        return cls(
            operation_id=o.operation_id,
            served_by=o.served_by.value,
            response=dict(o.response),
            modern_response=dict(o.modern_response) if o.modern_response is not None else None,
            divergence=DivergenceDTO.from_domain(o.divergence) if o.divergence else None,
        )


class ParityDTO(BaseModel):
    operation_id: str
    total: int
    divergences: int
    parity_rate: float
    threshold: int
    recommendation: str

    @classmethod
    def from_domain(cls, p: ParityReport) -> "ParityDTO":
        return cls(
            operation_id=p.operation_id,
            total=p.total,
            divergences=p.divergences,
            parity_rate=p.parity_rate,
            threshold=p.threshold,
            recommendation=p.recommendation.value,
        )


def create_coexistence_router(container: CoexistenceContainer) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["coexistence"])

    @router.post("/operations", status_code=201, response_model=OperationDTO)
    def register_operation(body: RegisterOperationDTO) -> OperationDTO:
        op = container.register.execute(body.id, body.description, tuple(body.rule_refs))
        return OperationDTO.from_domain(op)

    @router.get("/operations", response_model=list[OperationDTO])
    def list_operations() -> list[OperationDTO]:
        return [OperationDTO.from_domain(o) for o in container.operations.all()]

    @router.put("/operations/{operation_id}/strategy", response_model=OperationDTO)
    def set_strategy(operation_id: str, body: StrategyDTO) -> OperationDTO:
        try:
            op = container.set_strategy.execute(operation_id, body.to_domain())
        except OperationNotFound:
            raise HTTPException(status_code=404, detail="operação não encontrada")
        return OperationDTO.from_domain(op)

    @router.post("/operations/{operation_id}/invoke", response_model=OutcomeDTO)
    def invoke(operation_id: str, request: dict[str, Any] = Body(default_factory=dict)) -> OutcomeDTO:
        try:
            outcome = container.route.execute(operation_id, request)
        except OperationNotFound:
            raise HTTPException(status_code=404, detail="operação não encontrada")
        return OutcomeDTO.from_domain(outcome)

    @router.get("/operations/{operation_id}/parity", response_model=ParityDTO)
    def parity(operation_id: str) -> ParityDTO:
        try:
            report = container.get_parity.execute(operation_id)
        except OperationNotFound:
            raise HTTPException(status_code=404, detail="operação não encontrada")
        return ParityDTO.from_domain(report)

    @router.get("/operations/{operation_id}/divergences", response_model=list[DivergenceDTO])
    def divergences(operation_id: str) -> list[DivergenceDTO]:
        return [DivergenceDTO.from_domain(d) for d in container.ledger.divergences_for(operation_id)]

    return router
