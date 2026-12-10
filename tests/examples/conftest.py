"""Fixtures do mini-SIGECC. Ver planejamento/fase-2-mini-sigecc.md, seção 9."""

from __future__ import annotations

import json

import pytest
import yaml

from tests.examples.apoio_mini_sigecc import MINI, SIGECC

FALTA = "ainda não existe: os arquivos do mini-SIGECC são escritos no passo 4 do SDD"


def _yaml(nome: str) -> dict:
    caminho = MINI / nome
    if not caminho.exists():
        pytest.fail(f"{caminho.relative_to(MINI.parents[1])} {FALTA}")
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def gabarito() -> dict:
    return _yaml("gabarito.yaml")


@pytest.fixture(scope="session")
def evidencias() -> dict:
    return _yaml("evidencias.yaml")


@pytest.fixture(scope="session")
def schema():
    def carregar(nome: str) -> dict:
        return json.loads((MINI / nome).read_text(encoding="utf-8"))

    return carregar


@pytest.fixture(scope="session")
def sigecc() -> None:
    """Falha com mensagem clara enquanto a pasta do código não existir."""
    if not SIGECC.is_dir():
        pytest.fail(f"examples/mini-sigecc/SIGECC/ {FALTA}")
