"""Servidor e navegador dos testes de tela (T14 a T16 da spec da Fase 1).

O app roda de verdade, num uvicorn em segundo plano, com SQLite migrado e as
pausas do agente zeradas. Quem entra é a conta criada pelo primeiro acesso,
"Ana Ribeiro, Arquiteta de Soluções" (decisão 16): assim a saudação, o avatar e
o autor na auditoria batem com a referência sem máscara.

Estes testes ficam fora da rodada normal (`-m "not tela"` no pyproject) e rodam
num job próprio do CI: `python -m pytest -m tela`.
"""

from __future__ import annotations

import asyncio
import os
import pathlib
import socket
import threading
import time
from typing import Iterator

import httpx
import pytest
import uvicorn
from alembic import command
from alembic.config import Config

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.config.settings import Settings

RAIZ = pathlib.Path(__file__).resolve().parents[2]
REFERENCIA = RAIZ / "prototipo" / "referencia" / "scionforge-croqui-v1.1.html"
SEGREDO = "segredo-do-primeiro-acesso-da-tela"
ANA = {
    "nome": "Ana Ribeiro",
    "email": "ana@exemplo.test",
    "cargo": "Arquiteta de Soluções",
    "senha": "senha-da-ana-para-a-tela",
}

TAMANHOS = {"desktop": (1440, 900), "celular": (390, 844)}


async def _sem_pausa(_: float) -> None:
    await asyncio.sleep(0)


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _migrar(url: str) -> None:
    anterior = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
    try:
        command.upgrade(Config(RAIZ / "alembic.ini"), "head")
    finally:
        if anterior is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = anterior


class Servidor:
    def __init__(self, pasta: pathlib.Path) -> None:
        url = f"sqlite:///{(pasta / 'tela.db').as_posix()}"
        _migrar(url)
        settings = Settings(database_url=url, credentials=("grupo", SEGREDO), version="tela")
        self.porta = _porta_livre()
        self.url = f"http://127.0.0.1:{self.porta}"
        app = create_app(settings=settings, esperar=_sem_pausa)
        self._servidor = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=self.porta, log_level="warning", lifespan="on")
        )
        self._linha = threading.Thread(target=self._servidor.run, daemon=True)

    def ligar(self) -> None:
        self._linha.start()
        limite = time.monotonic() + 20
        while not self._servidor.started:
            if time.monotonic() > limite:
                raise RuntimeError("o servidor de teste não ligou")
            time.sleep(0.05)
        resposta = httpx.post(
            f"{self.url}/primeiro-acesso",
            data={"segredo": SEGREDO, **ANA},
            headers={"Origin": self.url},
        )
        assert resposta.status_code in (200, 303), resposta.text

    def desligar(self) -> None:
        self._servidor.should_exit = True
        self._linha.join(timeout=10)


@pytest.fixture
def servidor(tmp_path: pathlib.Path) -> Iterator[Servidor]:
    """Um servidor e um banco novos por teste: cada jornada começa do zero."""
    s = Servidor(tmp_path)
    s.ligar()
    yield s
    s.desligar()


def entrar(pagina, servidor: Servidor) -> None:
    pagina.goto(f"{servidor.url}/entrar")
    pagina.fill("input[name=email]", ANA["email"])
    pagina.fill("input[name=senha]", ANA["senha"])
    pagina.click("form button")
    pagina.wait_for_url(f"{servidor.url}/")
