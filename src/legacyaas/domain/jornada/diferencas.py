"""Diferenças entre duas versões de uma camada (spec da Fase 1, seção 4.2).

Compara toda lista de entidades com `id` que aparece no conteúdo: o que
entrou, o que saiu e o que mudou. Não conhece o significado das listas, por
isso serve para capacidades, componentes, tabelas ou qualquer outra.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class Item:
    lista: str
    id: str
    nome: str


@dataclass(frozen=True)
class Diferencas:
    entrou: list[Item] = field(default_factory=list)
    saiu: list[Item] = field(default_factory=list)
    mudou: list[Item] = field(default_factory=list)

    @property
    def vazia(self) -> bool:
        return not (self.entrou or self.saiu or self.mudou)


def _entidades(conteudo: Mapping[str, Any]) -> dict[str, dict[str, Mapping[str, Any]]]:
    listas: dict[str, dict[str, Mapping[str, Any]]] = {}
    for chave, valor in conteudo.items():
        if isinstance(valor, list) and all(isinstance(x, Mapping) and "id" in x for x in valor):
            listas[chave] = {str(x["id"]): x for x in valor}
    return listas


def _item(lista: str, entidade: Mapping[str, Any]) -> Item:
    return Item(lista, str(entidade["id"]), str(entidade.get("nome", entidade["id"])))


def diferencas(antes: Mapping[str, Any], depois: Mapping[str, Any]) -> Diferencas:
    a, d = _entidades(antes), _entidades(depois)
    entrou, saiu, mudou = [], [], []
    for lista in sorted(a.keys() | d.keys()):
        velhas, novas = a.get(lista, {}), d.get(lista, {})
        entrou += [_item(lista, novas[i]) for i in novas if i not in velhas]
        saiu += [_item(lista, velhas[i]) for i in velhas if i not in novas]
        mudou += [_item(lista, novas[i]) for i in novas if i in velhas and novas[i] != velhas[i]]
    return Diferencas(entrou=entrou, saiu=saiu, mudou=mudou)
