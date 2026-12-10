"""T10 e T11 da spec da Fase 1 pela web, e /health (T5 da Fase 0).

Com ACESSO_SENHA configurada, tudo exige sessão, menos as rotas públicas.
Sem ela (só no ambiente local), o app abre sem login, como na Fase 0.
"""

from __future__ import annotations

import logging
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.config.settings import Settings
from tests.application.acesso.apoio import SEGREDO, SENHA_ADMIN, banco_migrado

ORIGEM = {"Origin": "http://testserver"}
SENHA_BETO = "senha-do-beto-456"
ADMIN = {"nome": "Ana Ribeiro", "email": "ana@exemplo.test", "cargo": "Arquiteta de Soluções", "senha": SENHA_ADMIN}


def _cliente(url: str, producao: bool = False) -> TestClient:
    settings = Settings(database_url=url, credentials=("grupo", SEGREDO), version="abc123", producao=producao)
    return TestClient(create_app(settings=settings), follow_redirects=False)


@pytest.fixture
def url(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> str:
    return banco_migrado(tmp_path, monkeypatch)


@pytest.fixture
def cliente(url: str) -> TestClient:
    return _cliente(url)


def _primeiro_acesso(cliente: TestClient):
    return cliente.post("/primeiro-acesso", data={"segredo": SEGREDO, **ADMIN}, headers=ORIGEM)


def _entrar(cliente: TestClient, email: str, senha: str):
    return cliente.post("/entrar", data={"email": email, "senha": senha}, headers=ORIGEM)


def _convidar_beto(cliente: TestClient) -> str:
    resp = cliente.post(
        "/equipe/convites",
        data={"nome": "Beto", "email": "beto@exemplo.test", "cargo": "Analista", "papel": "analista"},
        headers=ORIGEM,
    )
    assert resp.status_code == 200
    return re.search(r"/convite/([A-Za-z0-9_-]+)", resp.text).group(1)


# ---------------------------------------------------------------- T11: rotas fechadas


@pytest.mark.parametrize(
    "metodo,caminho",
    [("GET", "/docs"), ("GET", "/openapi.json"), ("POST", "/api/v1/projects"), ("GET", "/health/banco"),
     ("GET", "/nao-existe"), ("GET", "/equipe"), ("GET", "/dashboard"), ("POST", "/health")],
)
def test_sem_sessao_a_api_responde_401(cliente: TestClient, metodo: str, caminho: str) -> None:
    resp = cliente.request(metodo, caminho, headers={**ORIGEM, "Accept": "application/json"})
    assert resp.status_code == 401


def test_sem_sessao_a_pagina_leva_ao_login(cliente: TestClient) -> None:
    resp = cliente.get("/", headers={"Accept": "text/html"})
    assert resp.status_code == 303
    assert resp.headers["location"] == "/entrar"


def test_sessao_invalida_tambem_e_barrada(cliente: TestClient) -> None:
    cliente.cookies.set("sf_sessao", "inventado")
    assert cliente.get("/docs", headers={"Accept": "application/json"}).status_code == 401


def test_paginas_publicas(cliente: TestClient) -> None:
    assert cliente.get("/entrar").status_code == 200
    assert cliente.get("/primeiro-acesso").status_code == 200
    assert cliente.get("/health").status_code == 200


@pytest.mark.parametrize(
    "cabecalhos", [{}, {"Origin": "https://ataque.test"}, {"Origin": "null"}, {"Referer": "https://ataque.test/x"}],
    ids=["sem-origem", "outra-origem", "origem-nula", "referer-de-fora"],
)
def test_acao_sem_origem_valida_e_recusada(cliente: TestClient, cabecalhos: dict[str, str]) -> None:
    resp = cliente.post("/primeiro-acesso", data={"segredo": SEGREDO, **ADMIN}, headers=cabecalhos)
    assert resp.status_code == 403
    assert cliente.get("/primeiro-acesso").status_code == 200  # nada foi criado


def test_referer_da_mesma_origem_vale_quando_falta_origin(cliente: TestClient) -> None:
    resp = cliente.post("/primeiro-acesso", data={"segredo": SEGREDO, **ADMIN}, headers={"Referer": "http://testserver/primeiro-acesso"})
    assert resp.status_code == 303


# ---------------------------------------------------------------- T10: primeiro acesso


def test_primeiro_acesso_entra_e_some(cliente: TestClient) -> None:
    resp = _primeiro_acesso(cliente)
    assert resp.status_code == 303 and resp.headers["location"] == "/"
    cookie = resp.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "max-age=43200" in cookie
    assert "secure" not in cookie
    assert cliente.get("/", headers={"Accept": "text/html"}).status_code == 200
    assert cliente.get("/primeiro-acesso").status_code == 404
    assert _primeiro_acesso(cliente).status_code == 404


def test_primeiro_acesso_com_segredo_errado(cliente: TestClient) -> None:
    resp = cliente.post("/primeiro-acesso", data={"segredo": "errado", **ADMIN}, headers=ORIGEM)
    assert resp.status_code == 403
    assert "set-cookie" not in resp.headers


def test_senha_curta_volta_ao_formulario(cliente: TestClient) -> None:
    resp = cliente.post("/primeiro-acesso", data={"segredo": SEGREDO, **ADMIN, "senha": "curta"}, headers=ORIGEM)
    assert resp.status_code == 422
    assert "12 caracteres" in resp.text


def test_cookie_seguro_em_producao(url: str) -> None:
    resp = _primeiro_acesso(_cliente(url, producao=True))
    assert "secure" in resp.headers["set-cookie"].lower()


# ---------------------------------------------------------------- T10: login, convite, equipe


def test_entrar_e_sair(url: str) -> None:
    _primeiro_acesso(_cliente(url))
    cliente = _cliente(url)
    assert _entrar(cliente, "ana@exemplo.test", "errada-errada").status_code == 401
    assert _entrar(cliente, "ana@exemplo.test", SENHA_ADMIN).status_code == 303
    assert cliente.get("/docs").status_code == 200
    resp = cliente.post("/sair", headers=ORIGEM)
    assert resp.status_code == 303 and resp.headers["location"] == "/entrar"
    assert cliente.get("/docs", headers={"Accept": "application/json"}).status_code == 401


def test_cinco_erros_bloqueiam_pela_web(url: str) -> None:
    _primeiro_acesso(_cliente(url))
    cliente = _cliente(url)
    for _ in range(5):
        assert _entrar(cliente, "ana@exemplo.test", "errada-errada").status_code == 401
    resp = _entrar(cliente, "ana@exemplo.test", SENHA_ADMIN)
    assert resp.status_code == 401
    assert "bloqueado" in resp.text


def test_convite_ponta_a_ponta(url: str) -> None:
    admin = _cliente(url)
    _primeiro_acesso(admin)
    token = _convidar_beto(admin)

    beto = _cliente(url)
    pagina = beto.get(f"/convite/{token}")
    assert pagina.status_code == 200 and "beto@exemplo.test" in pagina.text
    resp = beto.post(f"/convite/{token}", data={"senha": SENHA_BETO}, headers=ORIGEM)
    assert resp.status_code == 303
    assert beto.get("/docs").status_code == 200
    assert beto.get("/equipe").status_code == 403  # analista não administra a equipe
    assert beto.get(f"/convite/{token}").status_code == 410  # já usado
    assert "beto@exemplo.test" in admin.get("/equipe").text


def test_admin_desativa_e_a_sessao_cai(url: str) -> None:
    admin = _cliente(url)
    _primeiro_acesso(admin)
    token = _convidar_beto(admin)
    beto = _cliente(url)
    beto.post(f"/convite/{token}", data={"senha": SENHA_BETO}, headers=ORIGEM)

    pagina = admin.get("/equipe").text
    beto_id = re.search(r'/equipe/([0-9a-f-]{36})/desativar', pagina).group(1)
    assert admin.post(f"/equipe/{beto_id}/desativar", headers=ORIGEM).status_code == 303
    assert beto.get("/docs", headers={"Accept": "application/json"}).status_code == 401


def test_convite_invalido(cliente: TestClient) -> None:
    assert cliente.get("/convite/inventado").status_code == 410


def test_senhas_e_tokens_nunca_aparecem_em_log_nem_resposta(url: str, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    admin = _cliente(url)
    respostas = [_primeiro_acesso(admin)]
    token = _convidar_beto(admin)
    beto = _cliente(url)
    respostas.append(beto.post(f"/convite/{token}", data={"senha": SENHA_BETO}, headers=ORIGEM))
    respostas.append(_entrar(_cliente(url), "beto@exemplo.test", "errada-mas-secreta"))
    texto = caplog.text + "".join(r.text for r in respostas)
    for segredo in (SENHA_ADMIN, SENHA_BETO, "errada-mas-secreta", SEGREDO):
        assert segredo not in texto


# ---------------------------------------------------------------- /health e modo local


def test_health_publico_sem_banco_e_com_versao() -> None:
    settings = Settings(database_url="postgresql://x:x@127.0.0.1:1/x", credentials=("grupo", SEGREDO), version="abc123")
    resp = TestClient(create_app(settings=settings)).get("/health")
    assert resp.status_code == 200
    assert resp.json()["versao"] == "abc123"


def test_sem_acesso_senha_o_app_local_abre_sem_login() -> None:
    assert TestClient(create_app()).get("/").status_code == 200
