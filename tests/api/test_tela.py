"""A tela da jornada servida pelo app (PR 7a): "/", "/tela/*" e "/api/v1/fonte".

O comportamento da tela no navegador é testado em tests/tela (Playwright).
Aqui fica o que não precisa de navegador.
"""

from __future__ import annotations

import json
import pathlib
import re
import tomllib

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.adapters.inbound.web.rotas_tela import PASTA_DA_TELA, _json_para_html
from legacyaas.config.settings import Settings
from tests.application.acesso.apoio import SEGREDO, SENHA_ADMIN, banco_migrado

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ORIGEM = {"Origin": "http://testserver"}
ADMIN = {"nome": "Ana Ribeiro", "email": "ana@exemplo.test", "cargo": "Arquiteta de Soluções", "senha": SENHA_ADMIN}


@pytest.fixture
def cliente(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    url = banco_migrado(tmp_path, monkeypatch)
    settings = Settings(database_url=url, credentials=("grupo", SEGREDO), version="abc123")
    return TestClient(create_app(settings=settings), follow_redirects=False)


def _logar(cliente: TestClient) -> None:
    assert cliente.post("/primeiro-acesso", data={"segredo": SEGREDO, **ADMIN}, headers=ORIGEM).status_code == 303


def _usuario_da_pagina(html: str) -> dict:
    achado = re.search(r'<script id="sf-usuario" type="application/json">(.*?)</script>', html)
    assert achado, "a página não traz quem está logado"
    return json.loads(achado.group(1))


def test_raiz_entrega_a_tela_com_quem_esta_logado(cliente: TestClient) -> None:
    _logar(cliente)
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert resposta.headers["cache-control"] == "no-store"
    assert '<script type="module" src="/tela/js/principal.js">' in resposta.text
    usuario = _usuario_da_pagina(resposta.text)
    assert usuario["nome"] == "Ana Ribeiro" and usuario["cargo"] == "Arquiteta de Soluções"
    assert usuario["id"]


def test_sem_login_a_raiz_manda_para_a_entrada(cliente: TestClient) -> None:
    resposta = cliente.get("/", headers={"accept": "text/html"})
    assert resposta.status_code == 303 and resposta.headers["location"] == "/entrar"


def test_arquivos_da_tela_exigem_sessao(cliente: TestClient) -> None:
    assert cliente.get("/tela/js/jornada.js").status_code == 401
    _logar(cliente)
    resposta = cliente.get("/tela/js/jornada.js")
    assert resposta.status_code == 200
    assert "javascript" in resposta.headers["content-type"]
    assert cliente.get("/tela/css/croqui.css").status_code == 200


def test_sem_login_local_a_tela_abre_como_pessoa_local() -> None:
    resposta = TestClient(create_app()).get("/")
    assert resposta.status_code == 200
    assert _usuario_da_pagina(resposta.text) == {"id": "local"}


def test_nome_com_html_nao_fecha_o_script() -> None:
    texto = _json_para_html({"nome": "</script><script>alert(1)</script>", "cargo": "a & b"})
    assert "<" not in texto and ">" not in texto and "&" not in texto
    assert json.loads(texto) == {"nome": "</script><script>alert(1)</script>", "cargo": "a & b"}


def test_fonte_do_exemplo_existe_antes_de_qualquer_execucao(cliente: TestClient) -> None:
    _logar(cliente)
    fonte = cliente.get("/api/v1/fonte").json()
    assert fonte["nome"] and fonte["arvore"] and fonte["preparacao"]


def test_painel_antigo_saiu_da_raiz_e_ficou_em_dashboard(cliente: TestClient) -> None:
    _logar(cliente)
    raiz = cliente.get("/").text
    painel = cliente.get("/dashboard")
    assert painel.status_code == 200
    assert "sf-usuario" in raiz and "sf-usuario" not in painel.text


def test_todos_os_arquivos_da_tela_vao_no_pacote() -> None:
    """A instalação limpa (CI) só leva o que o package-data lista."""
    config = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    padroes = config["tool"]["setuptools"]["package-data"]["legacyaas.adapters.inbound.web"]
    base = PASTA_DA_TELA.parent
    cobertos = {p for padrao in padroes for p in base.glob(padrao)}
    existentes = {p for p in PASTA_DA_TELA.rglob("*") if p.is_file()}
    assert existentes and existentes <= cobertos, sorted(str(p) for p in existentes - cobertos)
