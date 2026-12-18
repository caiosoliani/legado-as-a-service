"""Rotas da jornada (seção 4.8): T7 e T9 pela web, autoria (decisão 10) e T11 para as rotas novas.

O app roda dentro de `with TestClient(...)`, que mantém o mesmo laço de eventos
entre as requisições: o agente trabalha em segundo plano e `ocioso()` espera
ele terminar. O relógio é o de teste: nenhuma pausa espera de verdade.
"""

from __future__ import annotations

import json
import pathlib

import pytest
from fastapi.testclient import TestClient

from legacyaas.adapters.inbound.api.app import create_app
from legacyaas.adapters.inbound.api.jornada_router import OpcoesSSE
from legacyaas.config.settings import Settings
from tests.application.acesso.apoio import SEGREDO, SENHA_ADMIN, banco_migrado
from tests.application.jornada.apoio import Relogio

ORIGEM = {"Origin": "http://testserver"}
ADMIN = {"nome": "Ana Ribeiro", "email": "ana@exemplo.test", "cargo": "Arquiteta de Soluções", "senha": SENHA_ADMIN}
BASE = "/api/v1/execucoes"


def _app(url: str, *, login: bool = True, sse: OpcoesSSE | None = None, relogio: Relogio | None = None):
    settings = Settings(database_url=url, credentials=("grupo", SEGREDO) if login else None)
    relogio = relogio or Relogio()
    return create_app(settings=settings, agora=relogio.agora, esperar=relogio.esperar, opcoes_sse=sse)


@pytest.fixture
def url(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> str:
    return banco_migrado(tmp_path, monkeypatch)


@pytest.fixture
def relogio() -> Relogio:
    return Relogio()


@pytest.fixture
def cliente(url: str, relogio: Relogio):
    app = _app(url, sse=OpcoesSSE(ping_s=0.01, max_pings=1), relogio=relogio)
    with TestClient(app, follow_redirects=False) as c:
        assert c.post("/primeiro-acesso", data={"segredo": SEGREDO, **ADMIN}, headers=ORIGEM).status_code == 303
        yield c


def _ocioso(c: TestClient) -> None:
    c.portal.call(c.app.state.jornada.ocioso)


def _post(c: TestClient, caminho: str, **corpo):
    return c.post(caminho, json=corpo, headers=ORIGEM)


def _ultimo(c: TestClient) -> int:
    return c.get(f"{BASE}/atual").json()["ultimo_evento"]


def _iniciar(c: TestClient, velocidade: float = 1) -> str:
    resp = _post(c, BASE, velocidade=velocidade)
    assert resp.status_code == 201
    _ocioso(c)
    return resp.json()["id"]


def _aprovar(c: TestClient, execucao: str, camada: int):
    resp = _post(c, f"{BASE}/{execucao}/camadas/{camada}/aprovar", ultimo_evento=_ultimo(c))
    _ocioso(c)
    return resp


# ------------------------------------------------------------ fluxo básico


def test_iniciar_e_retomar_a_execucao_atual(cliente) -> None:
    assert cliente.get(f"{BASE}/atual").status_code == 404
    execucao = _iniciar(cliente, velocidade=2)
    atual = cliente.get(f"{BASE}/atual").json()
    assert atual["id"] == execucao
    assert atual["velocidade"] == 2
    assert atual["camadas"]["0"] == "em_revisao"
    assert atual["camadas"]["1"] == "bloqueada"
    assert atual["concluida"] is False


def test_aprovar_avanca_e_a_auditoria_mostra_nome_e_cargo(cliente) -> None:
    execucao = _iniciar(cliente)
    assert _aprovar(cliente, execucao, 0).status_code == 200
    assert cliente.get(f"{BASE}/atual").json()["camadas"]["1"] == "em_revisao"

    registros = cliente.get(f"{BASE}/{execucao}/auditoria").json()
    assert len(registros) == 1
    registro = registros[0]
    assert registro["acao"] == "camada_aprovada"
    assert registro["autor_nome"] == "Ana Ribeiro"
    assert registro["autor_cargo"] == "Arquiteta de Soluções"
    assert registro["hash_curto"] == registro["hash"][:6]
    assert cliente.get(f"{BASE}/{execucao}/auditoria/verificacao").json() == {"integra": True, "quebra_em": None}


def test_versoes_e_diferencas_depois_do_ajuste(cliente) -> None:
    execucao = _iniciar(cliente)
    _aprovar(cliente, execucao, 0)
    resp = _post(cliente, f"{BASE}/{execucao}/camadas/1/ajustar", ultimo_evento=_ultimo(cliente), pedido="Separe Tributos")
    assert resp.status_code == 200
    _ocioso(cliente)

    v2 = cliente.get(f"{BASE}/{execucao}/camadas/1/versoes/2").json()
    assert v2["numero"] == 2
    assert "IOF" in {c["id"] for c in v2["conteudo"]["capacidades"]}
    diferencas = cliente.get(f"{BASE}/{execucao}/camadas/1/diferencas", params={"de": 1, "para": 2}).json()
    assert sorted(i["id"] for i in diferencas["entrou"]) == ["CPMF", "IOF"]
    assert [i["nome"] for i in diferencas["saiu"]] == ["Tributos"]
    assert cliente.get(f"{BASE}/{execucao}/camadas/1/versoes/9").status_code == 404


def test_regras_sugestoes_perguntas_e_convivencia(cliente) -> None:
    execucao = _iniciar(cliente)
    for n in range(4):
        _aprovar(cliente, execucao, n)
    assert _post(cliente, f"{BASE}/{execucao}/sugestoes/S1/decisao", ultimo_evento=_ultimo(cliente), guardar=True).status_code == 200
    assert _post(cliente, f"{BASE}/{execucao}/regras/lote", ultimo_evento=_ultimo(cliente)).status_code == 200
    corrigir = _post(
        cliente, f"{BASE}/{execucao}/regras/RN-207/decisao", ultimo_evento=_ultimo(cliente), decisao="corrigir", texto="Base de 30 dias."
    )
    assert corrigir.status_code == 200
    _ocioso(cliente)
    assert _post(cliente, f"{BASE}/{execucao}/perguntas", ultimo_evento=_ultimo(cliente), texto="E os juros?").status_code == 200
    assert _post(cliente, f"{BASE}/{execucao}/especialista", ultimo_evento=_ultimo(cliente), texto="RN-207").status_code == 200
    _ocioso(cliente)
    for regra in ("RN-208", "RN-160", "RN-044", "RN-151"):
        _post(cliente, f"{BASE}/{execucao}/regras/{regra}/decisao", ultimo_evento=_ultimo(cliente), decisao="aprovar")
    _aprovar(cliente, execucao, 4)
    assert _post(cliente, f"{BASE}/{execucao}/convivencia", ultimo_evento=_ultimo(cliente)).status_code == 200
    _ocioso(cliente)
    _aprovar(cliente, execucao, 5)
    assert cliente.get(f"{BASE}/atual").json()["concluida"] is True


def test_fonte_traz_arvore_e_codigo(cliente) -> None:
    execucao = _iniciar(cliente)
    fonte = cliente.get(f"{BASE}/{execucao}/fonte").json()
    assert fonte["nome"] == "SIGECC"
    assert "CCJUR03.cbl" in fonte["codigo"]


# ------------------------------------------------------------ erros


def test_t7_numero_de_evento_desatualizado_responde_409(cliente) -> None:
    execucao = _iniciar(cliente)
    visto = _ultimo(cliente)
    _post(cliente, f"{BASE}/{execucao}/especialista", ultimo_evento=visto, texto="quem sabe?")
    resp = _post(cliente, f"{BASE}/{execucao}/camadas/0/aprovar", ultimo_evento=visto)
    assert resp.status_code == 409
    assert resp.json() == {
        "detail": f"a tela está desatualizada: o último evento é o {visto + 1}",
        "ultimo_evento": visto + 1,
    }


def test_agente_trabalhando_responde_409(cliente, relogio) -> None:
    execucao = _iniciar(cliente)
    _aprovar(cliente, execucao, 0)
    relogio.segurar = True  # o ajuste para na primeira ferramenta
    _post(cliente, f"{BASE}/{execucao}/camadas/1/ajustar", ultimo_evento=_ultimo(cliente), pedido="Separe Tributos")
    resp = _post(cliente, f"{BASE}/{execucao}/camadas/1/aprovar", ultimo_evento=_ultimo(cliente))
    assert resp.status_code == 409
    assert resp.json() == {"detail": "o agente está trabalhando na camada 1", "camada": 1}
    cliente.portal.call(relogio.soltar)
    _ocioso(cliente)
    assert _aprovar(cliente, execucao, 1).status_code == 200


def test_transicao_invalida_responde_422(cliente) -> None:
    execucao = _iniciar(cliente)
    resp = _post(cliente, f"{BASE}/{execucao}/camadas/3/aprovar", ultimo_evento=_ultimo(cliente))
    assert resp.status_code == 422


def test_execucao_inexistente_responde_404(cliente) -> None:
    resp = _post(cliente, f"{BASE}/00000000-0000-0000-0000-000000000009/camadas/0/aprovar", ultimo_evento=0)
    assert resp.status_code == 404


def test_corpo_sem_ultimo_evento_e_recusado(cliente) -> None:
    execucao = _iniciar(cliente)
    assert _post(cliente, f"{BASE}/{execucao}/camadas/0/aprovar").status_code == 422


# ------------------------------------------------------------ T9: SSE


def _ler_sse(texto: str) -> list[dict]:
    """Converte o corpo SSE em eventos; comentários (ping) viram {"ping": True}."""
    blocos = []
    for bloco in texto.strip().split("\n\n"):
        if bloco.startswith(":"):
            blocos.append({"ping": True})
            continue
        campos = dict(linha.split(": ", 1) for linha in bloco.splitlines())
        blocos.append({"id": int(campos["id"]), "event": campos["event"], "data": json.loads(campos["data"])})
    return blocos


def test_t9_sse_entrega_tudo_em_ordem_e_mantem_viva(cliente) -> None:
    execucao = _iniciar(cliente)
    resp = cliente.get(f"{BASE}/{execucao}/eventos")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    eventos = _ler_sse(resp.text)
    assert eventos[-1] == {"ping": True}
    ids = [e["id"] for e in eventos if "id" in e]
    assert ids == list(range(1, _ultimo(cliente) + 1))
    primeiro = eventos[0]
    assert primeiro["event"] == "execucao_iniciada"
    assert primeiro["data"]["autor_nome"] == "Ana Ribeiro"


def test_t9_last_event_id_entrega_so_o_que_falta(cliente) -> None:
    execucao = _iniciar(cliente)
    total = _ultimo(cliente)
    resp = cliente.get(f"{BASE}/{execucao}/eventos", headers={"Last-Event-ID": "5"})
    ids = [e["id"] for e in _ler_sse(resp.text) if "id" in e]
    assert ids == list(range(6, total + 1))


def test_t9_sse_execucao_inexistente(cliente) -> None:
    assert cliente.get(f"{BASE}/00000000-0000-0000-0000-000000000009/eventos").status_code == 404


# ------------------------------------------------------------ T11 e modo local


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [("POST", BASE), ("GET", f"{BASE}/atual"), ("GET", f"{BASE}/00000000-0000-0000-0000-000000000001/eventos")],
)
def test_t11_rotas_da_jornada_exigem_sessao(url, metodo, caminho) -> None:
    with TestClient(_app(url)) as c:
        resp = c.request(metodo, caminho, headers={**ORIGEM, "Accept": "application/json"})
        assert resp.status_code == 401


def test_sem_login_no_ambiente_local_o_autor_e_local(url) -> None:
    with TestClient(_app(url, login=False)) as c:
        execucao = _iniciar(c)
        _aprovar(c, execucao, 0)
        registro = c.get(f"{BASE}/{execucao}/auditoria").json()[0]
        assert registro["autor"] == "local"
        assert registro["autor_nome"] is None
