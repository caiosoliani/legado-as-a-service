"""T6, primeira metade: o roteiro da demonstração é válido contra o contrato.

O roteiro saiu de dentro do croqui (spec da Fase 1, seção 5). Estes testes
garantem três coisas:

1. os arquivos JSON seguem o contrato e as referências entre eles fecham
   (citação aponta para trecho de código existente, sugestão para id existente...);
2. um roteiro quebrado é recusado ao carregar, com uma mensagem que diz onde;
3. nenhum texto se perdeu na conversão: os textos simples aparecem, letra por
   letra, na referência v1.1 aprovada.
"""

from __future__ import annotations

import copy
import pathlib
import tomllib

import pytest

from legacyaas.adapters.outbound.jornada.demo import (
    PASTA_DO_ROTEIRO,
    RoteiroInvalido,
    carregar_roteiro,
    ler_arquivos,
    texto_plano,
    validar_roteiro,
)

RAIZ = pathlib.Path(__file__).resolve().parents[3]
REFERENCIA = (RAIZ / "prototipo" / "referencia" / "scionforge-croqui-v1.1.html").read_text(encoding="utf-8")

ARQUIVOS = [
    "fonte.json",
    "camada-0.json",
    "camada-1.json",
    "camada-2.json",
    "camada-3.json",
    "camada-4.json",
    "camada-5.json",
    "narrativa.json",
    "gates.json",
    "sugestoes.json",
    "incertezas.json",
    "ajustes.json",
    "conversa.json",
]


@pytest.fixture(scope="module")
def roteiro():
    return carregar_roteiro()


@pytest.fixture
def dados():
    return ler_arquivos(PASTA_DO_ROTEIRO)


# ------------------------------------------------------------ arquivos


def test_os_arquivos_da_secao_5_existem() -> None:
    presentes = sorted(p.name for p in PASTA_DO_ROTEIRO.glob("*.json"))
    assert presentes == sorted(ARQUIVOS)


def test_o_roteiro_entra_no_pacote_publicado() -> None:
    """Sem isto, o Docker instala o pacote sem os JSON e a demonstração não liga."""
    pyproject = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    dados_do_pacote = pyproject["tool"]["setuptools"]["package-data"]
    assert "roteiro/*.json" in dados_do_pacote["legacyaas.adapters.outbound.jornada.demo"]


def test_o_roteiro_completo_carrega(roteiro) -> None:
    assert roteiro.fonte.nome
    assert sorted(roteiro.camadas) == [0, 1, 2, 3, 4, 5]


# ------------------------------------------------------------ contrato e referências


def test_citacao_fora_do_trecho_de_codigo_e_recusada(dados) -> None:
    quebrado = copy.deepcopy(dados)
    passo = quebrado["narrativa.json"]["camadas"]["1"][4]
    passo["refs"]["c1"]["ate"] = 99999
    with pytest.raises(RoteiroInvalido, match="CCEXT07.cbl"):
        validar_roteiro(quebrado)


def test_marcador_sem_referencia_e_recusado(dados) -> None:
    quebrado = copy.deepcopy(dados)
    quebrado["narrativa.json"]["camadas"]["1"][4]["texto"] += " {{c9}}"
    with pytest.raises(RoteiroInvalido, match="c9"):
        validar_roteiro(quebrado)


def test_sugestao_inexistente_e_recusada(dados) -> None:
    quebrado = copy.deepcopy(dados)
    quebrado["narrativa.json"]["camadas"]["1"].append({"tipo": "sugestao", "id": "S99"})
    with pytest.raises(RoteiroInvalido, match="S99"):
        validar_roteiro(quebrado)


def test_regra_de_capacidade_inexistente_e_recusada(dados) -> None:
    quebrado = copy.deepcopy(dados)
    quebrado["camada-4.json"]["regras"][0]["capacidade"] = "NAO_EXISTE"
    with pytest.raises(RoteiroInvalido, match="NAO_EXISTE"):
        validar_roteiro(quebrado)


def test_tipo_de_passo_desconhecido_e_recusado(dados) -> None:
    quebrado = copy.deepcopy(dados)
    quebrado["narrativa.json"]["camadas"]["0"].append({"tipo": "camada_aprovada"})
    with pytest.raises(RoteiroInvalido):
        validar_roteiro(quebrado)


def test_cada_sugestao_aparece_uma_vez_e_na_camada_declarada(roteiro) -> None:
    vistas: dict[str, int] = {}
    for camada, passos in roteiro.narrativa.camadas.items():
        for passo in passos:
            if passo.tipo == "sugestao":
                assert passo.id not in vistas, f"{passo.id} aparece duas vezes"
                vistas[passo.id] = camada
    assert vistas == {sid: s.camada for sid, s in roteiro.sugestoes.items()}


def test_todas_as_citacoes_do_roteiro_cabem_no_codigo(roteiro) -> None:
    """Redundante com a validação, mas lista as citações: se o número cair, algo sumiu."""
    citacoes = [ref for _, ref in roteiro.todas_as_referencias() if ref.tipo == "citacao"]
    assert len(citacoes) >= 12
    for ref in citacoes:
        trecho = roteiro.fonte.codigo[ref.arquivo]
        assert trecho.inicio <= ref.de <= ref.ate <= trecho.inicio + len(trecho.linhas) - 1


# ------------------------------------------------------------ fidelidade ao croqui


def _textos_simples(roteiro) -> list[str]:
    textos: list[str] = []
    for s in roteiro.sugestoes.values():
        textos += [s.titulo, s.descricao]
    for itens in roteiro.incertezas.values():
        textos += itens
    for g in roteiro.gates.values():
        textos += [g.titulo, g.botao, *g.itens, *g.ajustes]
    camada_1 = roteiro.camadas[1]
    for cap in camada_1["capacidades"] + roteiro.ajustes[1].incluidos("capacidades"):
        textos += [cap["nome"], cap["descricao"]]
    for regra in roteiro.camadas[4]["regras"]:
        textos.append(regra["texto"])
    return textos


def test_textos_simples_sao_identicos_aos_da_referencia(roteiro) -> None:
    faltando = [t for t in _textos_simples(roteiro) if t not in REFERENCIA]
    assert not faltando, f"textos que não estão na referência v1.1: {faltando}"


@pytest.mark.parametrize(
    ("camada", "indice", "esperado"),
    [
        (
            0,
            4,
            "7 segredos e 2.314 dados pessoais foram mascarados. Nenhum foi enviado ao modelo. "
            "Exemplo: a senha do JBNOT045:9 virou SEGREDO-03.",
        ),
        (
            1,
            4,
            "Encontrei 11 capacidades de negócio, organizadas em 4 domínios. Duas acendem alerta:\n"
            "Extrato recalcula tarifa por conta própria no batch noturno (CCEXT07:638).\n"
            "Cheque Especial tem 37 programas escritos por uma única pessoa.",
        ),
        (
            3,
            4,
            "Confirmei o acoplamento: TB_TARIFA_COBRADA tem dois escritores. E encontrei 40 minutos por noite "
            "gastos no JBNOT045:3, que roda a CPMF sem gravar nada desde 2008 (CCCPMF01:33).",
        ),
    ],
)
def test_falas_com_citacao_dizem_o_mesmo_que_o_croqui(roteiro, camada, indice, esperado) -> None:
    """A citação vira dado, mas o texto visível continua o do croqui (cite mostra arquivo:linha)."""
    passo = roteiro.narrativa.camadas[camada][indice]
    assert texto_plano(passo.texto, passo.refs) == esperado


def test_a_sugestao_de_correcao_da_rn_207_e_a_do_croqui(roteiro) -> None:
    correcao = roteiro.camadas[4]["correcoes_sugeridas"]["RN-207"]
    assert correcao["rotulo"] in REFERENCIA
    assert correcao["texto"] in REFERENCIA


def test_a_configuracao_de_convivencia_e_a_do_croqui(roteiro) -> None:
    yaml = roteiro.camadas[5]["convivencia"]["configuracao"]
    assert yaml.startswith("operation: calcular-tarifa")
    assert yaml in REFERENCIA
