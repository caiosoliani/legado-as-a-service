"""T5 da spec da Fase 1: diferenças calculadas entre versões."""

from __future__ import annotations

from legacyaas.domain.jornada.diferencas import Item, diferencas
from tests.domain.jornada.apoio import CAMADA_1_V1, CAMADA_1_V2


def test_v1_para_v2_da_camada_1() -> None:
    d = diferencas(CAMADA_1_V1, CAMADA_1_V2)
    assert d.entrou == [Item("capacidades", "IMP_A", "Imposto ativo"), Item("capacidades", "IMP_X", "Imposto extinto")]
    assert d.saiu == [Item("capacidades", "IMP", "Impostos")]
    assert d.mudou == [Item("capacidades", "EST", "Estoque")]
    assert not d.vazia


def test_versoes_iguais_nao_tem_diferenca() -> None:
    assert diferencas(CAMADA_1_V1, CAMADA_1_V1).vazia


def test_compara_todas_as_listas_de_entidades_com_id() -> None:
    antes = {"componentes": [{"id": "A"}], "ligacoes": [{"id": "A>B"}], "total": 3, "notas": ["x"]}
    depois = {"componentes": [{"id": "A"}, {"id": "B"}], "ligacoes": [], "total": 4, "notas": ["y"]}
    d = diferencas(antes, depois)
    assert d.entrou == [Item("componentes", "B", "B")]
    assert d.saiu == [Item("ligacoes", "A>B", "A>B")]
    assert d.mudou == []


def test_lista_que_so_existe_de_um_lado() -> None:
    d = diferencas({}, {"capacidades": [{"id": "N", "nome": "Nova"}]})
    assert d.entrou == [Item("capacidades", "N", "Nova")]
