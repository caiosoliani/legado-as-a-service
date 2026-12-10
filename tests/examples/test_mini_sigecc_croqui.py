"""O mini-SIGECC diz o mesmo que o croqui (spec, seções 4 e 6.6; seção 9, testes 1 e 7).

O croqui é só lido, nunca alterado.
"""

from __future__ import annotations

import pathlib

import pytest

from tests.examples import apoio_mini_sigecc as m

TRECHOS = m.trechos_do_croqui()


def test_o_croqui_tem_os_oito_trechos():
    # Protege a leitura do HTML: se o croqui mudar de formato, o teste avisa.
    assert len(TRECHOS) == 8
    assert len(m.regras_do_croqui()) == 12


@pytest.mark.parametrize("trecho", TRECHOS, ids=[t["nome"] for t in TRECHOS])
def test_trecho_do_croqui_aparece_nas_mesmas_linhas(trecho, gabarito, sigecc):
    arquivo = trecho["caminho"]
    assert (m.SIGECC / arquivo).is_file(), f"{arquivo} não existe"
    todas = m.linhas(arquivo)
    # Única exceção ao byte a byte: o croqui mostra o segredo já mascarado.
    rotulos = {
        s["sentinela"]: f"[SEGREDO-{s['id'][2:]}]"
        for s in gabarito["redacao"]["segredos"]
        if s["arquivo"] == arquivo
    }
    for i, esperada in enumerate(trecho["linhas"]):
        numero = trecho["inicio"] + i
        assert numero <= len(todas), f"{arquivo} termina antes da linha {numero}"
        real = todas[numero - 1]
        for sentinela, rotulo in rotulos.items():
            real = real.replace(sentinela, rotulo)
        assert real == esperada, f"{arquivo}:{numero}"


def test_regras_iguais_as_do_croqui(gabarito):
    do_croqui = {r["id"]: r for r in m.regras_do_croqui()}
    do_gabarito = {r["id"]: r for r in gabarito["regras"]}
    assert do_gabarito.keys() == do_croqui.keys()

    for rid, c in do_croqui.items():
        g = do_gabarito[rid]
        assert g["capacidade"] == c["cap"], rid
        assert g["texto"] == c["txt"], rid
        assert pathlib.PurePosixPath(g["citacao"]["arquivo"]).name == c["arquivo"], rid
        assert (g["citacao"]["de"], g["citacao"]["ate"]) == (c["de"], c["ate"]), rid
        if c["extra"]:
            nome, linha = c["extra"].split(":")
            assert pathlib.PurePosixPath(g["citacao_extra"]["arquivo"]).name == nome, rid
            assert g["citacao_extra"].get("linha") == int(linha), rid
        else:
            assert "citacao_extra" not in g, rid
        assert ("conflito" in g["marcas"]) == c["conflito"], rid
        assert ("depende_parametro" in g["marcas"]) == c["revisao"], rid
        assert ("gravacao_condicional" in g["marcas"]) == c["morta"], rid


def test_recorte_crud_igual_ao_do_croqui(gabarito):
    colunas, linhas_croqui = m.crud_do_croqui()
    crud = gabarito["crud"]
    assert crud["recorte_croqui"]["repositorios"] == colunas
    assert crud["recorte_croqui"]["programas"] == [p for p, _ in linhas_croqui]

    fora_do_dono = {(e["programa"], e["repositorio"]) for e in crud["escrita_fora_do_dono"]}
    for prog, valores in linhas_croqui:
        linha = crud["matriz"].get(prog, {})
        for col in colunas:
            v = valores.get(col)
            op = linha.get(col)
            onde = f"{prog} × {col}"
            if v is None:
                assert op is None, onde
            elif v == "Cx":  # escrita fora da capacidade dona
                assert m.letras(op) == {"C"}, onde
                assert (prog, col) in fora_do_dono, onde
            elif v == "C*":  # grava só com parâmetro ligado
                assert isinstance(op, dict) and m.letras(op) == {"C"}, onde
            else:
                assert m.letras(op) == set(v), onde
