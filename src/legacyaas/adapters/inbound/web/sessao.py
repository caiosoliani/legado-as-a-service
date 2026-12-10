"""Exige sessão em tudo, menos nas rotas públicas, e confere a origem das ações.

Substitui a senha única da Fase 0. O usuário logado fica em `request.state.usuario`.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, RedirectResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from legacyaas.application.acesso import ServicoDeAcesso

COOKIE_DE_SESSAO = "sf_sessao"
_METODOS_SEGUROS = {"GET", "HEAD", "OPTIONS"}
_PAGINAS_PUBLICAS = {"/entrar", "/primeiro-acesso"}


def _publica(metodo: str, caminho: str) -> bool:
    if metodo == "GET" and caminho == "/health":
        return True
    return caminho in _PAGINAS_PUBLICAS or caminho.startswith("/convite/")


def mesma_origem(request: Request) -> bool:
    """A ação veio de uma página deste próprio site.

    Compara só o host: atrás do proxy do Render o app vê http, e o navegador, https.
    """
    origem = request.headers.get("origin") or request.headers.get("referer")
    if not origem or origem == "null":
        return False
    return urlsplit(origem).netloc == request.headers.get("host")


class MiddlewareDeSessao:
    def __init__(self, app: ASGIApp, servico: ServicoDeAcesso) -> None:
        self._app = app
        self._servico = servico

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        request = Request(scope)
        metodo, caminho = request.method, request.url.path

        if metodo not in _METODOS_SEGUROS and not mesma_origem(request):
            await PlainTextResponse("Origem não permitida", status_code=403)(scope, receive, send)
            return

        token = request.cookies.get(COOKIE_DE_SESSAO, "")
        usuario = await run_in_threadpool(self._servico.usuario_da_sessao, token) if token else None
        scope.setdefault("state", {})["usuario"] = usuario

        if usuario is not None or _publica(metodo, caminho):
            await self._app(scope, receive, send)
            return
        if metodo == "GET" and "text/html" in request.headers.get("accept", ""):
            resposta = RedirectResponse("/entrar", status_code=303)
        else:
            resposta = JSONResponse({"detail": "login necessário"}, status_code=401)
        await resposta(scope, receive, send)
