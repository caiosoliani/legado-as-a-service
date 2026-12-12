"""T14: em cada tela principal, o texto visível do sistema é o mesmo da referência.

A jornada inteira é percorrida uma vez, nos dois lados ao mesmo tempo, e o texto
é comparado nos pontos que a spec lista (seção 8). Relógio e hashes ficam
mascarados.

Diferenças previstas, e só elas, são ignoradas onde aparecem:

- A partir da camada 5, o agente guarda no backlog as sugestões ainda abertas, e
  isso entra na auditoria (spec, seção 4.3 e pendência do 6b). A referência não
  audita essas decisões: o número de registros e as linhas do agente na
  auditoria ficam de fora da comparação.
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser

from tests.tela.apoio import Comparacao, Lado
from tests.tela.conftest import REFERENCIA, TAMANHOS, Servidor, entrar

pytestmark = pytest.mark.tela

AUDITORIA_DO_AGENTE = (
    re.compile(r"Auditoria\s+\d+"),
    re.compile(r"\d+ registros na trilha de auditoria"),
    re.compile(r"^IA\s*\n[^\n]*· Agente de mapeamento[^\n]*\n[^\n]*#hash[^\n]*$", re.M),
)

PENDENTES_DA_CAMADA_4 = ("RN-208", "RN-160", "RN-044", "RN-151")


def _gate(n: int) -> str:
    return f'#gate [data-approve-phase="{n}"]'


def _aprovar(c: Comparacao, n: int) -> None:
    c.clicar(_gate(n))
    if n < 5:
        c.esperar(_gate(n + 1))
    else:
        c.esperar(".summary")


@pytest.mark.parametrize("tamanho", list(TAMANHOS))
def test_texto_visivel_igual_ao_da_referencia(browser: Browser, servidor: Servidor, tamanho: str) -> None:
    largura, altura = TAMANHOS[tamanho]
    opcoes = {"viewport": {"width": largura, "height": altura}, "reduced_motion": "reduce", "locale": "pt-BR"}

    ref = browser.new_context(**opcoes).new_page()
    ref.clock.install()
    ref.goto(REFERENCIA.as_uri())

    sis = browser.new_context(**opcoes).new_page()
    sis.clock.install()
    entrar(sis, servidor)

    c = Comparacao(Lado("referência", ref), Lado("sistema", sis))

    c.conferir("entrada")
    c.clicar("#useSample", avancar=1_000)
    c.conferir("preparação")
    c.esperar(_gate(0))
    c.conferir("gate da camada 0")

    _aprovar(c, 0)
    c.conferir("gate da camada 1")

    c.clicar("#gate [data-adjust]", avancar=1_000)
    c.clicar('#gate [data-adjfill="0"]', avancar=0)
    c.clicar("#gate [data-adjsend]")
    c.esperar("#gate .pill.acc")
    c.conferir("camada 1, versão v2 com diferenças")

    _aprovar(c, 1)
    c.conferir("gate da camada 2")
    # A camada 2 abre aproximada numa capacidade: sobe ao mapa inteiro e volta.
    c.tecla("Escape")
    c.conferir("mapa inteiro na camada 2")
    c.clicar('#canvas .map [data-m="TAR"]', avancar=5_000)
    c.conferir("mapa aproximado em Tarifas")

    _aprovar(c, 2)
    c.conferir("gate da camada 3")
    _aprovar(c, 3)
    c.conferir("gate da camada 4, bloqueado")

    c.clicar('#gate [data-edit="RN-207"]', avancar=1_000)
    c.conferir("regras, com a RN-207 aberta")
    c.clicar('[data-fill="RN-207"]', avancar=0)
    c.clicar('[data-save="RN-207"]')
    c.esperar("#row-RN-207 .status.adj")
    for regra in PENDENTES_DA_CAMADA_4:
        c.clicar(f"#row-{regra} [data-approve]")
        c.esperar(f"#row-{regra} .status.ok")
    c.esperar(f"{_gate(4)}:not([disabled])")
    c.conferir("gate da camada 4, liberado")

    c.tecla("Control+k")
    c.conferir("paleta de comandos")
    c.tecla("Escape")

    for aba in ("ins", "unk", "act", "aud"):
        c.clicar(f'[data-b="{aba}"]', avancar=1_000)
        c.conferir(f"painel inferior, aba {aba}")

    _aprovar(c, 4)
    c.conferir("roadmap", AUDITORIA_DO_AGENTE)
    _aprovar(c, 5)
    c.conferir("resumo", AUDITORIA_DO_AGENTE)

    assert not c.diferencas, "\n\n".join(c.diferencas)
