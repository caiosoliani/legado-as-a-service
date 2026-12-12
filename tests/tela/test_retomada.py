"""T16: percorre até a camada 3, fecha o navegador, abre de novo e confere a tela.

Fechar o navegador é fechar o contexto inteiro. O de novo recebe só o que um
navegador de verdade guarda: cookies e `localStorage` (tema, velocidade, abas).
Tudo o mais, da conversa à auditoria, tem de vir do servidor.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Browser, expect

from tests.tela.apoio import Lado
from tests.tela.conftest import TAMANHOS, Servidor, entrar

pytestmark = pytest.mark.tela


def _gate(n: int) -> str:
    return f'#gate [data-approve-phase="{n}"]'


def test_fechar_e_abrir_o_navegador_retoma_do_mesmo_ponto(browser: Browser, servidor: Servidor) -> None:
    largura, altura = TAMANHOS["desktop"]
    opcoes = {"viewport": {"width": largura, "height": altura}, "reduced_motion": "reduce", "locale": "pt-BR"}

    contexto = browser.new_context(**opcoes)
    pagina = contexto.new_page()
    pagina.clock.install()
    entrar(pagina, servidor)
    lado = Lado("antes", pagina)

    lado.clicar("#useSample", avancar=10_000)
    lado.esperar(_gate(0))
    lado.clicar(_gate(0))
    lado.esperar(_gate(1))
    lado.clicar("#gate [data-adjust]", avancar=1_000)
    lado.clicar('#gate [data-adjfill="0"]', avancar=0)
    lado.clicar("#gate [data-adjsend]")
    lado.esperar("#gate .pill.acc")
    lado.clicar(_gate(1))
    lado.esperar(_gate(2))
    lado.clicar('[data-b="ins"]', avancar=1_000)
    lado.clicar('[data-keep="S1"]', avancar=1_000)
    lado.esperar(".ins .chip.inh")
    lado.clicar(_gate(2))
    lado.esperar(_gate(3))
    lado.clicar('[data-b="aud"]', avancar=1_000)

    antes = lado.texto()
    guardado = contexto.storage_state()
    contexto.close()

    contexto = browser.new_context(storage_state=guardado, **opcoes)
    pagina = contexto.new_page()
    pagina.clock.install()
    pagina.goto(f"{servidor.url}/")
    depois = Lado("depois", pagina)
    depois.esperar(_gate(3))
    expect(pagina.locator("#onb")).to_be_hidden()

    assert depois.texto() == antes
    contexto.close()
