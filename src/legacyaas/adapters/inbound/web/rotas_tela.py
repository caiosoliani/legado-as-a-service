"""A tela da jornada: o croqui em módulos, servido pelo próprio app (spec da Fase 1, seção 5).

`GET /` entrega a página com quem está logado embutido (decisão 3); os módulos
JavaScript e o CSS saem de `/tela/`, sem etapa de build. `GET /api/v1/fonte` é a
fonte que o provedor oferece antes de qualquer execução: a tela mostra a árvore
de arquivos e as etapas da preparação já na entrada.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from legacyaas.application.jornada import ServicoDaJornada

PASTA_DA_TELA = pathlib.Path(__file__).resolve().parent / "tela"
_MARCA_DO_USUARIO = "__USUARIO__"


def _json_para_html(dados: dict[str, Any]) -> str:
    """JSON que pode ir dentro de <script> sem fechar a tag nem abrir outra."""
    texto = json.dumps(dados, ensure_ascii=False)
    return texto.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def montar_tela(app: FastAPI, servico: ServicoDaJornada) -> None:
    modelo = (PASTA_DA_TELA / "index.html").read_text(encoding="utf-8")
    rotas = APIRouter()

    @rotas.get("/", response_class=HTMLResponse, include_in_schema=False)
    def tela(request: Request) -> HTMLResponse:
        usuario = getattr(request.state, "usuario", None)
        dados = (
            {"id": str(usuario.id), "nome": usuario.nome, "cargo": usuario.cargo}
            if usuario is not None
            else {"id": "local"}
        )
        pagina = modelo.replace(_MARCA_DO_USUARIO, _json_para_html(dados))
        return HTMLResponse(pagina, headers={"Cache-Control": "no-store"})

    @rotas.get("/api/v1/fonte", tags=["jornada"])
    def fonte() -> dict[str, Any]:
        return servico.fonte()

    app.include_router(rotas)
    app.mount("/tela", StaticFiles(directory=PASTA_DA_TELA), name="tela")
