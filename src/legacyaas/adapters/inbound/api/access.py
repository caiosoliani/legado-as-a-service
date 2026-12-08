"""Senha única por HTTP Basic. Temporária: sai quando o login da Fase 1 entrar."""

from __future__ import annotations

import base64
import binascii
import secrets

from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class BasicAccessMiddleware:
    """Protege todas as rotas, inclusive /docs e as inexistentes, menos GET /health."""

    def __init__(self, app: ASGIApp, credentials: tuple[str, str]) -> None:
        self._app = app
        self._expected = ":".join(credentials).encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or self._is_public(scope) or self._is_authorized(scope):
            await self._app(scope, receive, send)
            return
        response = PlainTextResponse(
            "Acesso restrito",
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="Scionforge", charset="UTF-8"'},
        )
        await response(scope, receive, send)

    @staticmethod
    def _is_public(scope: Scope) -> bool:
        return scope["method"] == "GET" and scope["path"] == "/health"

    def _is_authorized(self, scope: Scope) -> bool:
        scheme, _, token = Headers(scope=scope).get("authorization", "").partition(" ")
        if scheme.lower() != "basic":
            return False
        try:
            received = base64.b64decode(token, validate=True)
        except (binascii.Error, ValueError):
            return False
        return secrets.compare_digest(received, self._expected)
