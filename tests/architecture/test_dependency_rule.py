"""Fitness functions: provam a Regra de Dependência da Clean Architecture (RNF1/RNF6).

Sustentam a promessa de AGNOSTICISMO e desacoplamento:
- o DOMÍNIO não conhece aplicação, adaptadores, frameworks nem linguagem legada;
- a APLICAÇÃO orquestra só via ports — não importa adaptadores nem frameworks.

Se alguém acoplar uma camada interna a um detalhe externo, estes testes falham.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

SRC = pathlib.Path(__file__).resolve().parents[2] / "src" / "legacyaas"

# (nome da camada, prefixos de import proibidos, substrings proibidas)
LAYER_RULES = {
    "domain": (
        (
            "legacyaas.application",
            "legacyaas.adapters",
            "legacyaas.config",
            "fastapi",
            "anthropic",
            "uvicorn",
            "pydantic",
            "sqlalchemy",
            "alembic",
            "psycopg",
        ),
        ("cobol", "delphi", "antlr"),
    ),
    "application": (
        (
            "legacyaas.adapters",
            "legacyaas.config",
            "fastapi",
            "anthropic",
            "uvicorn",
            "sqlalchemy",
            "alembic",
            "psycopg",
        ),
        ("cobol", "delphi", "antlr"),
    ),
}


def _modules(layer: str) -> list[pathlib.Path]:
    return sorted((SRC / layer).rglob("*.py"))


def _imports(source: str) -> list[str]:
    tree = ast.parse(source)
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def _cases() -> list[tuple[str, pathlib.Path]]:
    cases: list[tuple[str, pathlib.Path]] = []
    for layer in LAYER_RULES:
        for module in _modules(layer):
            cases.append((layer, module))
    return cases


@pytest.mark.parametrize(
    "layer,module", _cases(), ids=lambda v: v.name if isinstance(v, pathlib.Path) else v
)
def test_layer_has_no_forbidden_imports(layer: str, module: pathlib.Path) -> None:
    forbidden_prefixes, forbidden_substrings = LAYER_RULES[layer]
    for imported in _imports(module.read_text(encoding="utf-8")):
        lowered = imported.lower()
        assert not imported.startswith(forbidden_prefixes), (
            f"[{layer}] {module.name} importa detalhe proibido: {imported}"
        )
        assert not any(bad in lowered for bad in forbidden_substrings), (
            f"[{layer}] {module.name} conhece linguagem legada concreta: {imported}"
        )


def test_layers_are_not_empty() -> None:
    assert _modules("domain"), "camada de domínio vazia"
    assert _modules("application"), "camada de aplicação vazia"
