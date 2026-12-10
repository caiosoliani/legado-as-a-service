"""O gabarito bate com os arquivos do mini-SIGECC (spec, seção 9, testes 2 a 6).

Cada conferência usa um leitor simples daqui (`apoio_mini_sigecc`), nunca o motor.
"""

from __future__ import annotations

import re
from collections import Counter

import jsonschema
import pytest

from tests.examples import apoio_mini_sigecc as m

# --------------------------------------------------------------------------- utilidades


def _citacoes(no, caminho="gabarito"):
    """Toda citação {arquivo, linha|de/ate} em qualquer ponto do gabarito."""
    if isinstance(no, dict):
        if "arquivo" in no and ("linha" in no or "de" in no):
            yield caminho, no
        for k, v in no.items():
            yield from _citacoes(v, f"{caminho}.{k}")
    elif isinstance(no, list):
        for i, v in enumerate(no):
            yield from _citacoes(v, f"{caminho}[{i}]")


def _itens(gabarito, tipo=None):
    return {
        i["nome"]: i
        for i in gabarito["componentes"]["itens"]
        if tipo is None or i["tipo"] == tipo
    }


def _programas_com_fonte(gabarito):
    return {n for n, i in _itens(gabarito, "programa").items() if i["arquivo"]}


# --------------------------------------------------------------------------- 6. formato


@pytest.mark.parametrize("nome", ["gabarito.schema.json", "evidencias.schema.json"])
def test_schemas_sao_validos(nome, schema):
    jsonschema.Draft202012Validator.check_schema(schema(nome))


def test_gabarito_segue_o_schema(gabarito, schema):
    jsonschema.validate(gabarito, schema("gabarito.schema.json"))


def test_evidencias_seguem_o_schema(evidencias, schema):
    jsonschema.validate(evidencias, schema("evidencias.schema.json"))


def test_gabarito_e_evidencias_ficam_fora_do_codigo_enviado(sigecc):
    nomes = {p.lower() for p in m.arquivos()}
    assert not [n for n in nomes if "gabarito" in n or "evidencia" in n]


def test_ids_unicos(gabarito, evidencias):
    for lista, chave in (
        (gabarito["regras"], "id"),
        (gabarito["incertezas"], "id"),
        (gabarito["achados"], "id"),
        (gabarito["redacao"]["segredos"], "id"),
        (gabarito["componentes"]["itens"], ("tipo", "nome")),
        (evidencias["itens"], "id"),
    ):
        # Componente é único por (tipo, nome): a transação TR21 e a tela TR21 coexistem.
        ids = [tuple(x[c] for c in chave) if isinstance(chave, tuple) else x[chave] for x in lista]
        assert len(ids) == len(set(ids)), Counter(ids).most_common(3)


def test_evidencias_apontam_para_o_que_existe(gabarito, evidencias):
    itens = {(i["tipo"], i["nome"]) for i in gabarito["componentes"]["itens"]}
    jobs = {j["nome"]: {p["passo"] for p in j["passos"]} for j in gabarito["batch"]["jobs"]}
    parametros = {p["nome"] for p in gabarito["parametros"]}
    regras = {r["id"] for r in gabarito["regras"]}
    autores = {a for por in gabarito["autoria"]["por_programa"].values() for a in por}

    for e in evidencias["itens"]:
        alvo = e["alvo"]
        tipo = alvo["tipo"]
        if tipo == "passo":
            assert alvo["passo"] in jobs.get(alvo["job"], set()), e["id"]
        elif tipo == "job":
            assert alvo["nome"] in jobs, e["id"]
        elif tipo == "parametro":
            assert alvo["nome"] in parametros, e["id"]
        elif tipo in ("ponto_de_entrada", "repositorio_dados"):
            assert (tipo, alvo["nome"]) in itens, e["id"]
        elif tipo == "regra":
            assert alvo["nome"] in regras, e["id"]
        elif tipo == "pessoa":
            assert alvo["nome"] in autores, e["id"]
        elif tipo == "agenda":
            assert {x["job"] for x in e["valor"]} <= jobs.keys(), e["id"]
        # "norma" aponta para fora do sistema; não há o que conferir.

    ids = {e["id"] for e in evidencias["itens"]}
    for a in gabarito["achados"]:
        assert set(a.get("evidencias", [])) <= ids, a["id"]
    for u in gabarito["incertezas"]:
        assert u.get("resolvida_por", "E-00") in ids | {"E-00"}, u["id"]


# --------------------------------------------------------------------------- 2. citações


def test_toda_citacao_existe_e_contem_o_que_diz(gabarito, sigecc):
    problemas = []
    for onde, cit in _citacoes(gabarito):
        if not (m.SIGECC / cit["arquivo"]).is_file():
            problemas.append(f"{onde}: {cit['arquivo']} não existe")
            continue
        trecho = m.linhas_citadas(cit)
        if not trecho:
            problemas.append(f"{onde}: linhas fora de {cit['arquivo']}")
        elif "contem" in cit and cit["contem"] not in "\n".join(trecho):
            problemas.append(f"{onde}: '{cit['contem']}' não está em {cit['arquivo']}")
    assert not problemas, "\n".join(problemas)


def test_valores_das_regras_estao_nas_linhas_citadas(gabarito, sigecc):
    for r in gabarito["regras"]:
        trecho = m.linhas_citadas(r["citacao"])
        if "citacao_extra" in r:
            trecho += m.linhas_citadas(r["citacao_extra"])
        texto = "\n".join(trecho)
        for v in r["valores"]:
            assert m.valor_literal(v) in texto, f"{r['id']}: {v}"


def test_passos_batch_estao_no_jcl(gabarito, sigecc):
    sem_fonte = {s["nome"] for s in gabarito["inventario"]["sem_fonte"]}
    utilitarios = set(_itens(gabarito, "utilitario_externo"))
    procs = {p["nome"]: p for p in gabarito["batch"]["procedimentos"]}
    for job in gabarito["batch"]["jobs"] + gabarito["batch"]["procedimentos"]:
        todas = m.linhas(job["arquivo"])
        for p in job["passos"]:
            linha = todas[p["linha"] - 1]
            alvo = p.get("executa") or p["executa_procedimento"]
            onde = f"{job['nome']}.{p['passo']}"
            assert re.match(rf"^//{p['passo']}\s+EXEC\s+(PGM=)?{alvo}\b", linha), onde
            if "executa_procedimento" in p:
                assert p["executa_procedimento"] in procs, onde
                assert p["resolve_para"] in {
                    q.get("executa") for q in procs[p["executa_procedimento"]]["passos"]
                }, onde
            assert p.get("sem_fonte", False) == (alvo in sem_fonte), onde
            assert p.get("utilitario_externo", False) == (alvo in utilitarios), onde


# --------------------------------------------------------------------------- 3. contagens


def test_contagens_por_adaptador(gabarito, sigecc):
    contagem: dict[str, list[int]] = {}
    resto = []
    for rel in m.arquivos():
        ad = m.adaptador_de(rel)
        if ad is None:
            resto.append(rel)
            continue
        c = contagem.setdefault(ad, [0, 0])
        c[0] += 1
        c[1] += len(m.linhas(rel))

    inv = gabarito["inventario"]
    declarado = {a["adaptador"]: [a["arquivos"], a["linhas"]] for a in inv["por_adaptador"]}
    assert declarado == contagem
    assert [inv["analisaveis"]["arquivos"], inv["analisaveis"]["linhas"]] == [
        sum(c[0] for c in contagem.values()),
        sum(c[1] for c in contagem.values()),
    ]
    assert sorted(inv["so_redacao"] + inv["ignorados"]) == sorted(resto)
    assert all(m.eh_binario(r) for r in inv["ignorados"])
    assert not any(m.eh_binario(r) for r in inv["so_redacao"])


def test_programas_sem_fonte_nao_tem_arquivo(gabarito, sigecc):
    nomes = {m.nome_de(r) for r in m.arquivos()}
    for s in gabarito["inventario"]["sem_fonte"]:
        assert s["nome"] not in nomes, s["nome"]
        assert s["nome"] in "\n".join(m.linhas_citadas(s["citado_em"])), s["nome"]


def test_autoria_pela_regra_da_spec(gabarito, sigecc):
    aut = gabarito["autoria"]
    por_programa, decadas = {}, Counter()
    for rel in m.arquivos():
        if m.adaptador_de(rel) == "cobol-programa":
            por_autor, por_decada = m.autoria_do_programa(rel)
            por_programa[m.nome_de(rel)] = dict(por_autor)
            decadas += por_decada

    assert aut["por_programa"] == por_programa
    assert aut["linhas_por_decada"] == dict(decadas)
    assert sorted(aut["programas_autor_unico"]) == sorted(
        p for p, a in por_programa.items() if len(a) == 1
    )


# --------------------------------------------------------------------------- componentes e CRUD


def test_todo_arquivo_analisavel_vira_componente(gabarito, sigecc):
    tipo_por_extensao = {
        ".cbl": "programa",
        ".cpy": "definicao_compartilhada",
        ".jcl": "job",
        ".prc": "procedimento",
        ".sql": "repositorio_dados",
        ".bms": "tela",
    }
    por_arquivo = {i["arquivo"]: i for i in gabarito["componentes"]["itens"] if i["arquivo"]}
    for rel in m.arquivos():
        ext = "." + rel.rsplit(".", 1)[-1]
        if ext in tipo_por_extensao:
            assert rel in por_arquivo, rel
            assert por_arquivo[rel]["tipo"] == tipo_por_extensao[ext], rel
            assert por_arquivo[rel]["nome"] == m.nome_de(rel), rel
    for rel in por_arquivo:
        assert (m.SIGECC / rel).is_file(), rel


def test_ligacoes_do_codigo_batem_com_o_gabarito(gabarito, sigecc):
    """Chamadas, COPY e telas lidas dos programas = as do gabarito, nem mais nem menos."""
    lidas = set()
    for rel in m.arquivos():
        if m.adaptador_de(rel) == "cobol-programa":
            lidas |= m.ligacoes_do_programa(rel)

    declaradas = set()
    for lig in gabarito["componentes"]["ligacoes"]:
        if lig["tipo"] in ("inicia", "executa"):
            continue  # vêm do CSD e do JCL, conferidos em outros testes
        if lig.get("modo") == "dinamica":
            declaradas.add((lig["de"], None, "chamada", "dinamica", lig["citacao"]["linha"]))
        else:
            declaradas.add((lig["de"], lig["para"], lig["tipo"], lig.get("modo")))
    assert declaradas == lidas, {"faltam": lidas - declaradas, "sobram": declaradas - lidas}

    nomes = set(_itens(gabarito))
    for lig in gabarito["componentes"]["ligacoes"]:
        assert lig["de"] in nomes, lig
        assert lig["para"] is None or lig["para"] in nomes, lig


def test_transacoes_iniciam_o_programa_do_csd(gabarito, sigecc):
    csd = [r for r in m.arquivos() if r.startswith("csd/")]
    definicoes = " ".join(m.texto(r) for r in csd).split("DEFINE")
    inicia = {
        (t.group(1), p.group(1))
        for d in definicoes
        if (t := re.search(r"TRANSACTION\((\w+)\)", d)) and (p := re.search(r"PROGRAM\((\w+)\)", d))
    }
    declaradas = {(lig["de"], lig["para"]) for lig in gabarito["componentes"]["ligacoes"] if lig["tipo"] == "inicia"}
    assert declaradas == inicia


def test_crud_do_codigo_bate_com_a_matriz(gabarito, sigecc):
    matriz = gabarito["crud"]["matriz"]
    for rel in m.arquivos():
        if m.adaptador_de(rel) != "cobol-programa":
            continue
        prog = m.nome_de(rel)
        lido = m.crud_do_programa(rel)
        declarado = {t: m.letras(op) for t, op in matriz.get(prog, {}).items()}
        assert declarado == lido, prog
    assert set(matriz) <= _programas_com_fonte(gabarito)
    repositorios = set(_itens(gabarito, "repositorio_dados"))
    assert {t for linha in matriz.values() for t in linha} <= repositorios


def test_escritores_multiplos_e_fora_do_dono(gabarito):
    crud = gabarito["crud"]
    escritores: dict[str, set[str]] = {}
    for prog, linha in crud["matriz"].items():
        for tabela, op in linha.items():
            if m.letras(op) & {"C", "U", "D"}:
                escritores.setdefault(tabela, set()).add(prog)
    multiplos = {t: sorted(p) for t, p in escritores.items() if len(p) > 1}
    assert {t: sorted(p) for t, p in crud["escritores_multiplos"].items()} == multiplos

    caps = {c["id"]: c for c in gabarito["capacidades"]["v1"]}
    dono_de = {t: c for c in caps for t in caps[c].get("repositorios_dono", [])}
    fora = sorted(
        (p, t, dono_de[t])
        for t, progs in escritores.items()
        if t in dono_de
        for p in progs
        if p not in caps[dono_de[t]]["membros"]
    )
    declarado = sorted((e["programa"], e["repositorio"], e["dono"]) for e in crud["escrita_fora_do_dono"])
    assert declarado == fora


def test_capacidades_repartem_os_programas(gabarito):
    caps = gabarito["capacidades"]
    membros = [p for c in caps["v1"] for p in c["membros"]]
    assert len(membros) == len(set(membros)), "programa em duas capacidades"
    assert set(membros).isdisjoint(caps["sem_capacidade"])
    assert set(membros) | set(caps["sem_capacidade"]) == _programas_com_fonte(gabarito)

    v2 = caps["v2_apos_separar_tributos"]
    substituida = next(c for c in caps["v1"] if c["id"] == v2["substitui"])
    assert sorted(p for c in v2["por"] for p in c["membros"]) == sorted(substituida["membros"])


# --------------------------------------------------------------------------- 4. segredos


def test_segredos_plantados(gabarito, sigecc):
    textos = {r: m.texto(r) for r in m.arquivos() if not m.eh_binario(r)}
    for s in gabarito["redacao"]["segredos"]:
        ocorrencias = [(r, n) for r, t in textos.items() for n, linha in enumerate(t.splitlines(), 1) if s["sentinela"] in linha]
        assert ocorrencias == [(s["arquivo"], s["linha"])], s["id"]
        # Baixa entropia: não dispara o gitleaks do CI (decisão D6).
        assert m.entropia(s["sentinela"]) < 3.5, s["id"]


# --------------------------------------------------------------------------- 5. dados pessoais


def test_dados_pessoais_sao_ficticios_e_contados(gabarito, sigecc):
    cpfs, emails = [], []
    for rel in m.arquivos():
        if not m.eh_binario(rel):
            cpfs += m.CPF.findall(m.texto(rel))
            emails += m.EMAIL.findall(m.texto(rel))
    esperado = gabarito["redacao"]["dados_pessoais"]
    assert len(cpfs) == esperado["cpf"]
    assert len(emails) == esperado["email"]
    assert not [c for c in cpfs if m.cpf_valido(c)], "CPF com dígito válido pode ser de alguém real"
    assert all(e.endswith("@exemplo.invalid") for e in emails)


# --------------------------------------------------------------------------- formato dos arquivos


def test_arquivos_de_texto_sao_ascii_com_lf(sigecc):
    for rel in m.arquivos():
        if m.eh_binario(rel):
            continue
        dados = (m.SIGECC / rel).read_bytes()
        assert dados.isascii(), rel
        assert b"\r" not in dados, rel
        assert dados.endswith(b"\n"), rel
        assert not [n for n, linha in enumerate(m.linhas(rel), 1) if linha != linha.rstrip()], rel


def test_cobol_e_jcl_em_formato_fixo(sigecc):
    for rel in m.arquivos():
        ad = m.adaptador_de(rel)
        if ad not in ("cobol-programa", "cobol-copybook", "jcl"):
            continue
        for n, linha in enumerate(m.linhas(rel), 1):
            assert len(linha) <= 72, f"{rel}:{n} passa da coluna 72"
            if ad != "jcl":
                assert not linha[:6].strip(), f"{rel}:{n} usa as colunas 1 a 6"
