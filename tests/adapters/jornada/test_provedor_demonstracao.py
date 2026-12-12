"""T6, segunda metade: o provedor de demonstração narra cada camada na ordem do croqui.

O provedor não grava nada nem conhece o relógio: devolve passos (o que o agente
diz, pensa e faz, com a pausa até o próximo) e, quando a camada muda, o conteúdo
novo. Quem grava é a aplicação, na PR 6b. Aqui o domínio `Jornada` faz esse
papel, para provar que os passos servem ao contrato do núcleo.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import pytest

from legacyaas.adapters.outbound.jornada.demo import ProvedorDemonstracao, texto_plano
from legacyaas.application.jornada import ProvedorDaJornada, Resultado
from legacyaas.domain.jornada import DecisaoRegra, EstadoJornada, Jornada, StatusRegra, TipoEvento
from legacyaas.domain.jornada.diferencas import diferencas

AGORA = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
ANA = "usuario-ana"

D, P, F, S, U, C = "agente_disse", "agente_pensou", "ferramenta", "sugestao", "incerteza", "convivencia_gerada"

ORDEM_DO_CROQUI = {
    0: [D, F, F, F, D, D, U, U],
    1: [P, F, F, F, D, S, S, U, U],
    2: [D, P, F, F, F, D, S, S, U, U],
    3: [P, F, F, F, D, S, S, U],
    4: [P, F, F, D, D, S, U, U],
    5: [P, F, F, F, D, U],
}


@pytest.fixture(scope="module")
def provedor() -> ProvedorDemonstracao:
    return ProvedorDemonstracao()


def _tipos(resultado: Resultado) -> list[str]:
    return [p.tipo.value for p in resultado.passos]


def _rodar(jornada: Jornada, provedor: ProvedorDemonstracao, camada: int) -> Resultado:
    """Faz o papel da aplicação: inicia, registra cada passo e conclui a camada."""
    jornada.iniciar_camada(camada, agora=AGORA)
    resultado = provedor.rodar_camada(jornada.estado, camada)
    for passo in resultado.passos:
        jornada.registrar(passo.tipo, passo.conteudo, agora=AGORA)
    jornada.concluir_camada(camada, resultado.conteudo, agora=AGORA)
    return resultado


def _aprovar(jornada: Jornada, camada: int) -> None:
    for regra in jornada.estado.pendencias_do_gate(camada):
        jornada.decidir_regra(regra, DecisaoRegra.APROVAR, autor=ANA, agora=AGORA)
    jornada.aprovar_camada(camada, autor=ANA, agora=AGORA)


def _jornada_ate(provedor: ProvedorDemonstracao, camada: int) -> Jornada:
    """Camadas anteriores aprovadas; `camada` em revisão."""
    jornada = Jornada.iniciar(
        UUID(int=1), fonte=provedor.fonte()["nome"], modo=provedor.modo, autor=ANA, agora=AGORA
    )
    for n in range(camada + 1):
        _rodar(jornada, provedor, n)
        if n < camada:
            _aprovar(jornada, n)
    return jornada


# ------------------------------------------------------------ contrato


def test_cumpre_a_porta_da_aplicacao(provedor) -> None:
    assert isinstance(provedor, ProvedorDaJornada)
    assert provedor.modo == "demonstracao"


def test_a_fonte_traz_arvore_codigo_e_preparacao(provedor) -> None:
    fonte = provedor.fonte()
    assert fonte["nome"] == "SIGECC"
    assert "CCTAR01.cbl" in fonte["codigo"]
    assert fonte["preparacao"][0] == {"etapa": "Extraindo arquivos", "resultado": "2.057 arquivos"}


# ------------------------------------------------------------ ordem das camadas


@pytest.mark.parametrize("camada", range(6))
def test_eventos_de_cada_camada_saem_na_ordem_do_croqui(provedor, camada) -> None:
    estado = _jornada_ate(provedor, camada - 1).estado if camada else EstadoJornada(execucao_id=UUID(int=1))
    assert _tipos(provedor.rodar_camada(estado, camada)) == ORDEM_DO_CROQUI[camada]


def test_so_emite_passos_que_a_jornada_aceita_registrar(provedor) -> None:
    jornada = _jornada_ate(provedor, 5)
    tipos = {e.tipo for e in jornada.eventos}
    assert {TipoEvento.AGENTE_DISSE, TipoEvento.FERRAMENTA, TipoEvento.SUGESTAO} <= tipos


def test_pausas_seguem_o_ritmo_do_croqui(provedor) -> None:
    passos = provedor.rodar_camada(EstadoJornada(execucao_id=UUID(int=1)), 1).passos
    pensou, graph, cluster, read = passos[0], passos[1], passos[2], passos[3]
    assert pensou.pausa_ms == 700 + 9 * 90
    assert (graph.pausa_ms, cluster.pausa_ms, read.pausa_ms) == (1100, 900, 600)
    assert graph.conteudo["contagem"] == {"total": 6104, "unidade": "arestas"}
    # A sugestão vai inteira no evento: a tela desenha o cartão sem ler o roteiro (PR 7a).
    assert passos[5].conteudo["id"] == "S1" and passos[5].pausa_ms == 300
    assert passos[5].conteudo["titulo"] == "Tarifas é a melhor primeira fatia"
    assert {"tipo", "descricao", "risco", "esforco", "camada"} <= set(passos[5].conteudo)


def test_cada_camada_conclui_com_conteudo_gate_e_indicadores(provedor) -> None:
    estado = EstadoJornada(execucao_id=UUID(int=1))
    for camada, mapeado in {0: 0, 1: 61, 2: 74, 3: 82, 4: 87}.items():
        conteudo = provedor.rodar_camada(estado, camada).conteudo
        assert conteudo["indicadores"]["mapeado"] == mapeado
        assert conteudo["gate"]["titulo"]
    assert provedor.rodar_camada(estado, 4).conteudo["indicadores"]["regras"] == 1847


def test_incertezas_saem_com_o_texto_da_camada(provedor) -> None:
    passos = provedor.rodar_camada(EstadoJornada(execucao_id=UUID(int=1)), 3).passos
    assert passos[-1].conteudo == {"texto": "A ordem real dos jobs depende do agendador, que não veio no repositório"}


def test_camada_2_cita_a_versao_aprovada_do_mapa(provedor) -> None:
    jornada = _jornada_ate(provedor, 1)
    sem_ajuste = provedor.rodar_camada(jornada.estado, 2).passos[1].conteudo["texto"]
    assert sem_ajuste.startswith("Usando a versão v1 do mapa de capacidades.")

    ajuste = provedor.ajustar(jornada.estado, 1, "Separe Tributos em IOF (ativo) e CPMF (extinta)")
    jornada.ajustar_camada(1, pedido="separe", conteudo=ajuste.conteudo, autor=ANA, agora=AGORA)
    jornada.aprovar_camada(1, autor=ANA, agora=AGORA)
    com_ajuste = provedor.rodar_camada(jornada.estado, 2).passos[1].conteudo["texto"]
    assert com_ajuste.startswith("Usando a versão v2 do mapa de capacidades (com IOF e CPMF separados).")


def test_camada_5_conta_as_sugestoes_nao_descartadas(provedor) -> None:
    jornada = _jornada_ate(provedor, 4)
    jornada.decidir_sugestao("S2", guardar=False, autor=ANA, agora=AGORA)
    consolidar = provedor.rodar_camada(jornada.estado, 5).passos[1]
    assert consolidar.conteudo["argumento"] == "6 sugestões não descartadas"


# ------------------------------------------------------------ ajustes (decisão 1B)


@pytest.mark.parametrize(
    ("camada", "pedido"),
    [
        (1, "Separe Tributos em IOF (ativo) e CPMF (extinta)"),
        (1, "dá pra dividir tributos em dois?"),
        (2, "Marque CCCPMF01 como código morto"),
        (3, "Confirme Tarifas como dona de TB_TARIFA_COBRADA"),
    ],
)
def test_ajuste_principal_cria_conteudo_novo(provedor, camada, pedido) -> None:
    jornada = _jornada_ate(provedor, camada)
    resultado = provedor.ajustar(jornada.estado, camada, pedido)
    assert resultado.conteudo is not None
    assert resultado.conteudo != jornada.estado.versao_atual(camada).conteudo
    assert _tipos(resultado)[-1] == D


def test_ajuste_da_camada_1_separa_tributos(provedor) -> None:
    jornada = _jornada_ate(provedor, 1)
    v1 = jornada.estado.versao_atual(1).conteudo
    v2 = provedor.ajustar(jornada.estado, 1, "Separe Tributos em IOF (ativo) e CPMF (extinta)").conteudo
    d = diferencas(v1, v2)
    assert sorted(i.id for i in d.entrou) == ["CPMF", "IOF"]
    assert [i.nome for i in d.saiu] == ["Tributos"]


def test_ajuste_da_camada_2_marca_o_codigo_morto(provedor) -> None:
    jornada = _jornada_ate(provedor, 2)
    v1 = jornada.estado.versao_atual(2).conteudo
    v2 = provedor.ajustar(jornada.estado, 2, "Marque CCCPMF01 como código morto").conteudo
    assert [i.id for i in diferencas(v1, v2).mudou] == ["CCCPMF01"]


def test_ajuste_da_camada_3_define_o_dono_da_tabela(provedor) -> None:
    jornada = _jornada_ate(provedor, 3)
    v2 = provedor.ajustar(jornada.estado, 3, "Confirme Tarifas como dona de TB_TARIFA_COBRADA").conteudo
    tabela = next(t for t in v2["tabelas"] if t["id"] == "TB_TARIFA_COBRADA")
    assert tabela["dono"] == "TAR"


@pytest.mark.parametrize(
    ("camada", "pedido"),
    [
        (1, "Junte Compensação e Movimentação"),
        (2, "Mova CCEXT07 para Tarifas"),
        (1, "quero outra coisa"),
        (4, "ajuste qualquer"),
    ],
)
def test_ajuste_nao_roteirizado_nao_muda_nada_e_diz_isso(provedor, camada, pedido) -> None:
    jornada = _jornada_ate(provedor, camada)
    resultado = provedor.ajustar(jornada.estado, camada, pedido)
    assert resultado.conteudo is None
    assert _tipos(resultado) == [D]
    texto = resultado.passos[0].conteudo["texto"]
    assert "No modo demonstração" in texto
    assert "Nada mudou na camada." in texto


def test_recusa_cita_o_ajuste_principal(provedor) -> None:
    jornada = _jornada_ate(provedor, 1)
    texto = provedor.ajustar(jornada.estado, 1, "Junte Compensação e Movimentação").passos[0].conteudo["texto"]
    assert "**Separe Tributos em IOF (ativo) e CPMF (extinta)**" in texto
    assert "na Fase 3" in texto


def test_repetir_o_ajuste_ja_aplicado_nao_cria_versao(provedor) -> None:
    jornada = _jornada_ate(provedor, 1)
    pedido = "Separe Tributos em IOF (ativo) e CPMF (extinta)"
    v2 = provedor.ajustar(jornada.estado, 1, pedido).conteudo
    jornada.ajustar_camada(1, pedido=pedido, conteudo=v2, autor=ANA, agora=AGORA)
    de_novo = provedor.ajustar(jornada.estado, 1, pedido)
    assert de_novo.conteudo is None
    assert "Nada mudou na camada." in de_novo.passos[0].conteudo["texto"]


# ------------------------------------------------------------ gerar de novo


@pytest.mark.parametrize("camada", [1, 2, 3])
def test_gerar_de_novo_e_estruturalmente_igual(provedor, camada) -> None:
    jornada = _jornada_ate(provedor, camada)
    resultado = provedor.gerar_de_novo(jornada.estado, camada)
    assert _tipos(resultado) == [F, D]
    eventos = jornada.gerar_de_novo(camada, conteudo=resultado.conteudo, autor=ANA, agora=AGORA)
    assert eventos[0].conteudo["nova"] is False


# ------------------------------------------------------------ conversa


@pytest.mark.parametrize(
    ("pergunta", "trecho"),
    [
        ("Onde está a tarifa?", "CCTAR01:1214"),
        ("como calcula os JUROS", "CCJUR03:87"),
        ("isso é código morto?", "JBNOT045:3"),
    ],
)
def test_responde_as_tres_perguntas_roteirizadas(provedor, pergunta, trecho) -> None:
    resultado = provedor.responder(EstadoJornada(execucao_id=UUID(int=1)), pergunta)
    assert _tipos(resultado) == [F, D]
    assert resultado.passos[0].conteudo["nome"] == "Search"
    passo = resultado.passos[1]
    assert trecho in texto_plano(passo.conteudo["texto"], passo.conteudo["refs"])


def test_pergunta_sem_evidencia_vira_incerteza(provedor) -> None:
    resultado = provedor.responder(EstadoJornada(execucao_id=UUID(int=1)), "Qual é a cor do mainframe?")
    assert _tipos(resultado) == [F, D, U]
    assert "sem inventar" in resultado.passos[1].conteudo["texto"]
    assert resultado.passos[2].conteudo == {"texto": "Qual é a cor do mainframe?"}


# ------------------------------------------------------------ reações às ações humanas


def test_correcao_da_rn_207_propaga_para_dois_fluxos(provedor) -> None:
    estado = EstadoJornada(execucao_id=UUID(int=1))
    resultado = provedor.reagir_a_correcao(estado, "RN-207")
    assert _tipos(resultado) == [F, D]
    assert resultado.passos[0].conteudo["resultado"] == "2 fluxos · 1 sugestão"
    assert "A camada 4 já pode ser aprovada." in resultado.passos[1].conteudo["texto"]


def test_correcao_de_outra_regra_propaga_para_um_fluxo(provedor) -> None:
    resultado = provedor.reagir_a_correcao(EstadoJornada(execucao_id=UUID(int=1)), "RN-160")
    assert resultado.passos[0].conteudo["resultado"] == "1 fluxo"
    assert "A RN-160 agora conta como" in texto_plano(resultado.passos[1].conteudo["texto"], {})


def test_convivencia_gera_a_configuracao_do_modulo_b(provedor) -> None:
    resultado = provedor.gerar_convivencia(EstadoJornada(execucao_id=UUID(int=1)))
    assert _tipos(resultado) == [C, D]
    assert resultado.passos[0].conteudo["operacao"] == "calcular-tarifa"
    assert resultado.passos[0].conteudo["configuracao"].startswith("operation: calcular-tarifa")


def test_conclusao_anuncia_o_fim(provedor) -> None:
    resultado = provedor.concluir(EstadoJornada(execucao_id=UUID(int=1)))
    assert _tipos(resultado) == [D]
    assert resultado.passos[0].conteudo["texto"].startswith("**Mapeamento concluído.**")


# ------------------------------------------------------------ a jornada inteira


def test_a_camada_4_exige_decisao_nas_cinco_regras_de_confianca_baixa(provedor) -> None:
    """Seção 6, correção 1, com os dados reais do roteiro."""
    estado = _jornada_ate(provedor, 4).estado
    assert estado.pendencias_do_gate(4) == ["RN-207", "RN-208", "RN-160", "RN-044", "RN-151"]
    assert estado.regras["RN-032"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert estado.regras["RN-118"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert estado.regras["RN-301"].status is StatusRegra.INATIVA


def test_a_jornada_inteira_roda_com_o_roteiro(provedor) -> None:
    jornada = _jornada_ate(provedor, 5)
    _aprovar(jornada, 5)
    estado = jornada.estado
    assert estado.concluida
    assert sorted(estado.sugestoes) == ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]
    assert len(estado.incertezas) == 10
