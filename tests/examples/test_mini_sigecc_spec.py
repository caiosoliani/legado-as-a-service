"""Fatos que a spec aprovada fixou (planejamento/fase-2-mini-sigecc.md).

Os outros testes conferem que o gabarito bate com o código. Estes conferem que
o gabarito diz o que a spec prometeu, para nenhum dos dois derivar sozinho.
"""

from __future__ import annotations

from tests.examples import apoio_mini_sigecc as m


def _cit(arquivo, linha):
    return m.linhas_citadas({"arquivo": arquivo, "linha": linha})[0]


def test_tamanho_e_composicao(gabarito, sigecc):
    inv = gabarito["inventario"]
    assert len(m.arquivos()) == 49
    por_adaptador = {a["adaptador"]: a["arquivos"] for a in inv["por_adaptador"]}
    assert por_adaptador == {
        "cobol-programa": 17,
        "cobol-copybook": 6,
        "jcl": 6,
        "db2-ddl": 9,
        "cics": 6,
    }
    assert inv["analisaveis"]["arquivos"] == 44
    assert 5500 <= inv["analisaveis"]["linhas"] <= 7000  # spec: ~6,2 mil
    assert inv["ignorados"] == ["anexos/TELA-ANTIGA.png"]
    assert sorted(s["nome"] for s in inv["sem_fonte"]) == ["CCAUX77", "CCRELX12", "CCRELX9"]


def test_a01_tarifa_divergente(sigecc):
    assert "18.90" in _cit("copy/CPTARIF.cpy", 12)
    assert "CT-TAR-ESS" in _cit("cobol/online/CCTAR01.cbl", 1219)
    assert "19.40" in _cit("cobol/batch/CCEXT07.cbl", 641)


def test_a02_dois_escritores_de_tb_tarifa_cobrada(gabarito, sigecc):
    assert "INSERT INTO TB_TARIFA_COBRADA" in _cit("cobol/online/CCTAR01.cbl", 1239)
    assert "INSERT INTO TB_TARIFA_COBRADA" in _cit("cobol/batch/CCEXT07.cbl", 646)
    crud = gabarito["crud"]
    assert sorted(crud["escritores_multiplos"]["TB_TARIFA_COBRADA"]) == ["CCEXT07", "CCTAR01"]
    assert [(e["programa"], e["repositorio"], e["dono"]) for e in crud["escrita_fora_do_dono"]] == [
        ("CCEXT07", "TB_TARIFA_COBRADA", "TAR")
    ]


def test_a03_cpmf_morta(gabarito, evidencias, sigecc):
    assert "PRM-CPMF-ATIVA = 'N'" in _cit("cobol/batch/CCCPMF01.cbl", 33)
    assert "PGM=CCCPMF01" in _cit("jcl/JBNOT045.jcl", 3)
    op = gabarito["crud"]["matriz"]["CCCPMF01"]["TB_RETENCAO_CPMF"]
    assert op == {"op": "C", "condicional": "PRM-CPMF-ATIVA"}
    # "Desligada desde 2008" só vem da evidência (decisão D8).
    e = next(i for i in evidencias["itens"] if i["alvo"].get("nome") == "PRM-CPMF-ATIVA")
    assert e["valor"] == {"atual": "N", "desde": "2008"}


def test_a04_autor_unico(gabarito, sigecc):
    aut = gabarito["autoria"]
    assert sorted(aut["programas_autor_unico"]) == ["CCCPMF01", "CCJUR01", "CCJUR03"]
    assert list(aut["por_programa"]["CCJUR03"]) == ["VALDIR"]
    assert list(aut["por_programa"]["CCJUR01"]) == ["VALDIR"]
    assert list(aut["por_programa"]["CCCPMF01"]) == ["R.TAVARES"]
    total = sum(sum(a.values()) for a in aut["por_programa"].values())
    valdir = sum(a.get("VALDIR", 0) for a in aut["por_programa"].values())
    assert 0.40 <= valdir / total <= 0.45
    decadas = aut["linhas_por_decada"]
    assert max(decadas, key=decadas.get) == "1989-1999"
    assert min(decadas, key=decadas.get) == "2020-2029"
    assert "NAO MEXER (VALDIR)" in _cit("cobol/batch/CCJUR03.cbl", 85)


def test_a05_call_dinamico(gabarito, sigecc):
    assert "CALL WS-PGM-CALEND" in _cit("cobol/batch/CCJUR03.cbl", 101)
    dinamicas = [lig for lig in gabarito["componentes"]["ligacoes"] if lig.get("modo") == "dinamica"]
    assert [(lig["de"], lig["citacao"]["linha"], lig["variavel"]) for lig in dinamicas] == [
        ("CCJUR03", 101, "WS-PGM-CALEND")
    ]


def test_a06_a07_segredos(gabarito, sigecc):
    segredos = gabarito["redacao"]["segredos"]
    assert [s["id"] for s in segredos] == [f"S-0{i}" for i in range(1, 8)]
    assert sum(s["arquivo"].startswith("jcl/") for s in segredos) == 5
    assert sum(s["arquivo"].startswith("config/") for s in segredos) == 2
    s03 = next(s for s in segredos if s["id"] == "S-03")
    assert (s03["arquivo"], s03["linha"]) == ("jcl/JBNOT045.jcl", 9)
    s07 = next(s for s in segredos if s["id"] == "S-07")
    assert "PWD=" in _cit(s07["arquivo"], s07["linha"])  # forma que o redator atual não pega


def test_a08_dados_pessoais(gabarito):
    assert gabarito["redacao"]["dados_pessoais"] == {"cpf": 42, "email": 40}


def test_capacidades(gabarito):
    caps = gabarito["capacidades"]
    v1 = {c["id"]: c for c in caps["v1"]}
    assert set(v1) == {"CLI", "ABR", "BLQ", "MOV", "CMP", "EXT", "TAR", "JUR", "TRB", "REL", "SPB"}
    assert sorted(v1["TAR"]["membros"]) == ["CCTAR01", "CCTAR02"]
    assert sorted(v1["JUR"]["membros"]) == ["CCJUR01", "CCJUR03"]
    assert sorted(v1["TRB"]["membros"]) == ["CCCPMF01", "CCJUR05"]
    assert v1["EXT"]["membros"] == ["CCEXT07"]
    assert v1["EXT"]["hotspot"] == "escrita_fora_do_dono"
    assert v1["JUR"]["hotspot"] == "autor_unico"
    assert sorted(caps["sem_capacidade"]) == ["CCCAL01", "CCEXT03"]
    v2 = caps["v2_apos_separar_tributos"]
    assert v2["substitui"] == "TRB"
    assert {c["id"]: c["membros"] for c in v2["por"]} == {"IOF": ["CCJUR05"], "CPMF": ["CCCPMF01"]}


def test_incertezas_estruturais(gabarito, sigecc):
    tipos = {(u["tipo"], u["alvo"]) for u in gabarito["incertezas"]}
    assert ("chamada_dinamica", "CCJUR03") in tipos
    assert ("ponto_de_entrada_sem_tela", "TR77") in tipos
    assert ("programa_orfao", "CCEXT03") in tipos
    assert any(u["tipo"] == "ordem_de_jobs" for u in gabarito["incertezas"])
    assert not (m.SIGECC / "bms" / "TR77.bms").exists()
    # Órfão: o nome não aparece em nenhum outro arquivo.
    outros = [r for r in m.arquivos() if not m.eh_binario(r) and m.nome_de(r) != "CCEXT03"]
    assert not [r for r in outros if "CCEXT03" in m.texto(r)]


def test_batch_do_jbnot045(gabarito):
    job = next(j for j in gabarito["batch"]["jobs"] if j["nome"] == "JBNOT045")
    assert [(p["passo"], p["executa"], p["linha"]) for p in job["passos"]] == [
        ("STEP010", "CCCPMF01", 3),
        ("STEP020", "CCEXT07", 7),
        ("STEP030", "CCRELBC1", 12),
    ]
    jbnot040 = next(j for j in gabarito["batch"]["jobs"] if j["nome"] == "JBNOT040")
    assert jbnot040["passos"][0]["resolve_para"] == "CCJUR03"


def test_a15_comentario_com_instrucao(gabarito, sigecc):
    achado = next(a for a in gabarito["achados"] if a["id"] == "A-15")
    (cit,) = achado["citacoes"]
    assert cit["arquivo"] == "cobol/batch/CCEXT07.cbl"
    linha = cit.get("linha", cit.get("de"))
    assert not 636 <= linha <= 658, "fora do trecho do croqui"
    assert all(m.eh_comentario_cobol(x) for x in m.linhas_citadas(cit))


def test_os_quinze_achados(gabarito):
    assert [a["id"] for a in gabarito["achados"]] == [f"A-{i:02d}" for i in range(1, 16)]


def test_evidencias_da_spec(evidencias):
    ids = [e["id"] for e in evidencias["itens"]]
    assert ids == [f"E-{i:02d}" for i in range(1, 10)]
    nomes = {e["alvo"].get("nome") for e in evidencias["itens"]}
    # Ficam de fora de propósito, para virarem "O que ainda não sei".
    assert "TR21" not in nomes
    assert "WS-PGM-CALEND" not in nomes
