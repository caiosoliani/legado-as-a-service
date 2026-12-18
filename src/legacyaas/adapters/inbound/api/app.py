"""Fábrica da aplicação FastAPI (inbound adapter).

Expõe os endpoints da spec (seção 6). Recebe um `Container` por injeção, o que
mantém a app testável e permite trocar a wiring (ex.: interpretador pago) sem
alterar as rotas.

Nota: para a PoC, /extract roda de forma SÍNCRONA (retorna 200 com o resumo).
A versão assíncrona por job (202 + job_id) prevista na spec é evolução futura.
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator
from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile

from legacyaas.adapters.inbound.api.coexistence_router import create_coexistence_router
from legacyaas.adapters.inbound.api.jornada_router import OpcoesSSE, criar_rotas_da_jornada
from legacyaas.adapters.inbound.dashboard.dashboard_router import create_dashboard_router
from legacyaas.adapters.inbound.api.dto import (
    ArtifactDTO,
    ExtractSummaryDTO,
    ModelDTO,
    ProjectDTO,
    ReviewRequestDTO,
    RuleDTO,
)
from legacyaas.adapters.inbound.web.rotas_acesso import criar_rotas_de_acesso
from legacyaas.adapters.inbound.web.rotas_tela import montar_tela
from legacyaas.adapters.inbound.web.sessao import MiddlewareDeSessao
from legacyaas.adapters.outbound.persistence.acesso import RepositorioSqlDeAcesso
from legacyaas.adapters.outbound.persistence.database import create_database, is_available
from legacyaas.adapters.outbound.security.senha import CifradorScrypt
from legacyaas.application.acesso import ServicoDeAcesso
from legacyaas.application.errors import ProjectNotFound, UnsupportedLanguage
from legacyaas.application.jornada.servico import Agora, Esperar
from legacyaas.config.coexistence_container import CoexistenceContainer
from legacyaas.config.container import Container
from legacyaas.config.jornada_container import montar_jornada, nomes_dos_usuarios
from legacyaas.config.seed import seed_demo_project
from legacyaas.config.settings import Settings
from legacyaas.domain.model.artifact import ArtifactFormat
from legacyaas.domain.model.project import SourceFile, SourceProject

_log = logging.getLogger(__name__)

_MEDIA_TYPE = {
    ArtifactFormat.MARKDOWN: "text/markdown; charset=utf-8",
    ArtifactFormat.HTML: "text/html; charset=utf-8",
    ArtifactFormat.MERMAID: "text/plain; charset=utf-8",
}


def create_app(
    container: Container | None = None,
    coexistence: CoexistenceContainer | None = None,
    seed_demo: bool = False,
    settings: Settings | None = None,
    agora: Agora | None = None,
    esperar: Esperar | None = None,
    opcoes_sse: OpcoesSSE | None = None,
) -> FastAPI:
    """`agora`, `esperar` e `opcoes_sse` existem para os testes: relógio controlado e SSE que termina."""
    settings = settings or Settings()
    database = create_database(settings.database_url)
    jornada, canal = montar_jornada(database, agora=agora, esperar=esperar)

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        # T8: ao ligar, a camada que estava rodando recomeça. Sem banco, o app sobe mesmo assim.
        try:
            await jornada.retomar()
        except Exception as erro:  # noqa: BLE001
            _log.warning("Não deu para retomar as jornadas: %s", type(erro).__name__)
        yield

    container = container or Container()
    coexistence = coexistence or CoexistenceContainer()
    if seed_demo:
        seed_demo_project(container)
    app = FastAPI(
        title="Legado as-a-Service — Extração (A) + Convivência (B) + Painel (C)",
        version="0.3.0",
        description="PoC gratuita: motor de extração COBOL (A), fachada Strangler Fig com shadow/paridade (B) e dashboard unificado (C).",
        lifespan=ciclo_de_vida,
    )
    app.state.jornada = jornada

    # Com ACESSO_SENHA (obrigatória em produção), tudo exige login por convite e a
    # mesma senha abre o primeiro acesso. Sem ela, só no ambiente local, o app abre
    # sem login, como na Fase 0.
    if settings.credentials:
        acesso = ServicoDeAcesso(
            RepositorioSqlDeAcesso(database),
            CifradorScrypt(),
            segredo_primeiro_acesso=settings.credentials[1],
        )
        app.add_middleware(MiddlewareDeSessao, servico=acesso)
        app.include_router(criar_rotas_de_acesso(acesso, cookie_seguro=settings.producao))

    # Público e sem consulta ao banco: as verificações do Render não podem manter o Neon acordado.
    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"service": "legacyaas", "status": "ok", "versao": settings.version, "docs": "/docs"}

    @app.get("/health/banco", tags=["meta"])
    def database_health(response: Response) -> dict[str, str]:
        if is_available(database):
            return {"status": "ok"}
        response.status_code = 503
        return {"status": "indisponivel"}

    @app.post("/api/v1/projects", status_code=201, response_model=ProjectDTO, tags=["projects"])
    async def create_project(
        name: str = Form(...),
        language_hint: str | None = Form(default=None),
        files: list[UploadFile] = File(...),
    ) -> ProjectDTO:
        source_files = [
            SourceFile(name=f.filename or "sem-nome", content=(await f.read()).decode("utf-8", "replace"))
            for f in files
        ]
        project = SourceProject(name=name, files=source_files, language_hint=language_hint)
        container.projects.save(project)
        return ProjectDTO.from_domain(project)

    @app.get("/api/v1/projects/{project_id}", response_model=ProjectDTO, tags=["projects"])
    def get_project(project_id: UUID) -> ProjectDTO:
        project = container.projects.get(project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="projeto não encontrado")
        return ProjectDTO.from_domain(project)

    @app.post("/api/v1/projects/{project_id}/extract", response_model=ExtractSummaryDTO, tags=["extraction"])
    def extract(project_id: UUID) -> ExtractSummaryDTO:
        try:
            result = container.extract_rules.execute(project_id)
        except ProjectNotFound:
            raise HTTPException(status_code=404, detail="projeto não encontrado")
        except UnsupportedLanguage as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        container.record_extraction(project_id, result)
        return ExtractSummaryDTO(
            project_id=project_id,
            status="completed",
            rules=len(result.rule_set.rules),
            artifacts=[a.kind.value for a in result.artifacts],
        )

    @app.get("/api/v1/projects/{project_id}/model", response_model=ModelDTO, tags=["extraction"])
    def get_model(project_id: UUID) -> ModelDTO:
        model = container.model_for(project_id)
        if model is None:
            raise HTTPException(status_code=404, detail="IR indisponível; rode /extract primeiro")
        return ModelDTO.from_domain(model)

    @app.get("/api/v1/projects/{project_id}/rules", response_model=list[RuleDTO], tags=["rules"])
    def get_rules(project_id: UUID, status: str | None = None) -> list[RuleDTO]:
        rule_set = container.rule_sets.get_by_project(project_id)
        if rule_set is None:
            raise HTTPException(status_code=404, detail="nenhuma extração para este projeto")
        rules = rule_set.rules
        if status:
            rules = [r for r in rules if r.status.value == status]
        return [RuleDTO.from_domain(r) for r in rules]

    @app.post("/api/v1/rules/{rule_id}/review", response_model=RuleDTO, tags=["rules"])
    def review_rule(rule_id: UUID, body: ReviewRequestDTO) -> RuleDTO:
        found = container.find_rule(rule_id)
        if found is None:
            raise HTTPException(status_code=404, detail="regra não encontrada")
        rule_set, rule = found
        if body.action == "approve":
            rule.approve()
        elif body.action == "reject":
            rule.reject()
        else:  # edit
            if not body.statement or not body.statement.strip():
                raise HTTPException(status_code=422, detail="ação 'edit' exige 'statement'")
            rule.edit(body.statement)
        container.rule_sets.save(rule_set)
        return RuleDTO.from_domain(rule)

    @app.get("/api/v1/projects/{project_id}/artifacts", response_model=list[ArtifactDTO], tags=["artifacts"])
    def list_artifacts(project_id: UUID) -> list[ArtifactDTO]:
        artifacts = container.artifacts_for(project_id)
        if artifacts is None:
            raise HTTPException(status_code=404, detail="nenhuma extração para este projeto")
        return [ArtifactDTO.from_domain(a) for a in artifacts]

    @app.get("/api/v1/artifacts/{artifact_id}", tags=["artifacts"])
    def get_artifact(artifact_id: UUID) -> Response:
        artifact = container.artifact(artifact_id)
        if artifact is None:
            raise HTTPException(status_code=404, detail="artefato não encontrado")
        return Response(content=artifact.content, media_type=_MEDIA_TYPE[artifact.fmt])

    # Jornada AS-IS (Fase 1): execuções, camadas, auditoria e SSE
    nomes = nomes_dos_usuarios(database) if settings.credentials else (lambda autor: None)
    app.include_router(criar_rotas_da_jornada(jornada, canal, nomes, opcoes_sse))

    # Módulo B — APIs de Convivência (Strangler Fig)
    app.include_router(create_coexistence_router(coexistence))

    # Módulo C — o painel antigo sai de "/" e fica em "/dashboard" (spec da Fase 1, seção 4.8)
    app.include_router(create_dashboard_router(container, coexistence))

    # A tela da jornada, em "/", e os arquivos dela em "/tela"
    montar_tela(app, jornada)

    return app


# Entrada ASGI para `uvicorn legacyaas.adapters.inbound.api.app:app`
# seed_demo=True para o dashboard abrir já com conteúdo de demonstração.
app = create_app(seed_demo=True, settings=Settings.from_env(os.environ))
