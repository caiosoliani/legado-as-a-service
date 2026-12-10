"""T1, T2 e T3 da spec da Fase 1: jornada como sequência de eventos."""

from __future__ import annotations

import pytest

from legacyaas.domain.jornada import (
    AGENTE,
    DecisaoRegra,
    EstadoCamada,
    Jornada,
    StatusRegra,
    TipoEvento,
    TransicaoInvalida,
)
from tests.domain.jornada.apoio import (
    ANA,
    BETO,
    CAMADA_1_V1,
    CAMADA_1_V2,
    CONTEUDOS,
    EXECUCAO,
    instante,
    jornada_ate,
    nova_jornada,
    rodar_camada,
)


def _reconstruida(jornada: Jornada) -> Jornada:
    return Jornada.reconstruir(jornada.eventos)


# ---------------------------------------------------------------- T1: soma dos eventos


def test_inicio_tem_camada_0_liberada_e_as_demais_bloqueadas() -> None:
    estado = nova_jornada().estado
    assert estado.execucao_id == EXECUCAO
    assert estado.camadas[0] is EstadoCamada.LIBERADA
    assert all(estado.camadas[n] is EstadoCamada.BLOQUEADA for n in range(1, 6))
    assert estado.ultimo_seq == 1
    assert not estado.concluida


def test_eventos_sao_numerados_em_sequencia_sem_buracos() -> None:
    jornada = jornada_ate(2)
    assert [e.seq for e in jornada.eventos] == list(range(1, len(jornada.eventos) + 1))
    assert all(e.execucao_id == EXECUCAO for e in jornada.eventos)


def test_comando_devolve_so_os_eventos_que_criou() -> None:
    jornada = jornada_ate(0)
    novos = jornada.aprovar_camada(0, autor=ANA, agora=instante(5))
    assert [e.tipo for e in novos] == [TipoEvento.CAMADA_APROVADA]
    assert novos[-1] == jornada.eventos[-1]


@pytest.mark.parametrize("ponto", range(6))
def test_reconstruir_dos_eventos_da_o_mesmo_estado_em_cada_ponto(ponto: int) -> None:
    jornada = jornada_ate(ponto)
    assert _reconstruida(jornada).estado == jornada.estado


def test_jornada_completa_conclui_apos_aprovar_a_camada_5() -> None:
    jornada = jornada_ate(5)
    novos = jornada.aprovar_camada(5, autor=ANA, agora=instante(60))
    assert [e.tipo for e in novos] == [TipoEvento.CAMADA_APROVADA, TipoEvento.EXECUCAO_CONCLUIDA]
    assert jornada.estado.concluida
    assert all(jornada.estado.camadas[n] is EstadoCamada.APROVADA for n in range(6))
    assert _reconstruida(jornada).estado == jornada.estado


def test_sugestoes_incertezas_e_perguntas_aparecem_no_estado() -> None:
    jornada = jornada_ate(1)
    jornada.registrar(TipoEvento.PERGUNTA_ESPECIALISTA, {"texto": "Qual base de juros?"}, autor=ANA, agora=instante(15))
    estado = jornada.estado
    assert estado.sugestoes == {"S0": None, "S1": None}
    assert estado.incertezas == [(0, "Dúvida da camada 0"), (1, "Dúvida da camada 1")]
    assert estado.perguntas_especialista == ["Qual base de juros?"]


def test_eventos_guardam_autor_camada_tentativa_e_hora() -> None:
    jornada = jornada_ate(0)
    disse = next(e for e in jornada.eventos if e.tipo is TipoEvento.AGENTE_DISSE)
    assert (disse.autor, disse.camada, disse.tentativa, disse.quando) == (AGENTE, 0, 1, instante(0))
    aprovou = jornada.aprovar_camada(0, autor=BETO, agora=instante(3))[0]
    assert (aprovou.autor, aprovou.camada) == (BETO, 0)


def test_registrar_nao_aceita_tipos_que_mudam_o_estado_das_camadas() -> None:
    jornada = jornada_ate(0)
    with pytest.raises(TransicaoInvalida):
        jornada.registrar(TipoEvento.CAMADA_APROVADA, {}, agora=instante(1))


# ---------------------------------------------------------------- T2: transições e versões


def test_camada_rodando_e_depois_em_revisao() -> None:
    jornada = nova_jornada()
    jornada.iniciar_camada(0, agora=instante())
    assert jornada.estado.camadas[0] is EstadoCamada.RODANDO
    jornada.concluir_camada(0, CONTEUDOS[0], agora=instante(1))
    assert jornada.estado.camadas[0] is EstadoCamada.EM_REVISAO
    assert jornada.estado.camadas[1] is EstadoCamada.BLOQUEADA


def test_aprovar_libera_a_proxima() -> None:
    jornada = jornada_ate(0)
    jornada.aprovar_camada(0, autor=ANA, agora=instante(2))
    assert jornada.estado.camadas[0] is EstadoCamada.APROVADA
    assert jornada.estado.camadas[1] is EstadoCamada.LIBERADA


@pytest.mark.parametrize(
    "preparar,camada",
    [
        (lambda j: None, 1),  # bloqueada
        (lambda j: j.iniciar_camada(0, agora=instante()), 0),  # rodando
        (lambda j: (rodar_camada(j, 0), j.aprovar_camada(0, autor=ANA, agora=instante(2))), 0),  # já aprovada
        (lambda j: None, 0),  # liberada, ainda não rodou
    ],
    ids=["bloqueada", "rodando", "ja-aprovada", "nao-rodou"],
)
def test_nao_aprova_camada_fora_de_revisao(preparar, camada: int) -> None:
    jornada = nova_jornada()
    preparar(jornada)
    antes = len(jornada.eventos)
    with pytest.raises(TransicaoInvalida):
        jornada.aprovar_camada(camada, autor=ANA, agora=instante(9))
    assert len(jornada.eventos) == antes


def test_nao_inicia_camada_bloqueada_nem_aprovada() -> None:
    jornada = nova_jornada()
    with pytest.raises(TransicaoInvalida):
        jornada.iniciar_camada(1, agora=instante())
    rodar_camada(jornada, 0)
    jornada.aprovar_camada(0, autor=ANA, agora=instante(2))
    with pytest.raises(TransicaoInvalida):
        jornada.iniciar_camada(0, agora=instante(3))


def test_concluir_pede_camada_rodando() -> None:
    jornada = nova_jornada()
    with pytest.raises(TransicaoInvalida):
        jornada.concluir_camada(0, CONTEUDOS[0], agora=instante())


def test_concluir_cria_a_versao_1_com_hash_do_conteudo() -> None:
    jornada = jornada_ate(1)
    versoes = jornada.estado.versoes[1]
    assert [v.numero for v in versoes] == [1]
    assert versoes[0].conteudo == CAMADA_1_V1
    assert len(versoes[0].hash) == 64
    assert jornada.estado.versao_atual(1).numero == 1


def test_ajustar_cria_a_versao_seguinte_e_mantem_a_anterior() -> None:
    jornada = jornada_ate(1)
    novos = jornada.ajustar_camada(1, pedido="Separe impostos", conteudo=CAMADA_1_V2, autor=ANA, agora=instante(13))
    assert novos[0].tipo is TipoEvento.CAMADA_AJUSTADA
    assert novos[0].conteudo["pedido"] == "Separe impostos"
    versoes = jornada.estado.versoes[1]
    assert [v.numero for v in versoes] == [1, 2]
    assert versoes[0].conteudo == CAMADA_1_V1
    assert jornada.estado.versao_atual(1).conteudo == CAMADA_1_V2
    assert jornada.estado.camadas[1] is EstadoCamada.EM_REVISAO


def test_aprovar_fixa_a_versao_atual() -> None:
    jornada = jornada_ate(1)
    jornada.ajustar_camada(1, pedido="Separe impostos", conteudo=CAMADA_1_V2, autor=ANA, agora=instante(13))
    evento = jornada.aprovar_camada(1, autor=ANA, agora=instante(14))[0]
    assert jornada.estado.versao_aprovada[1] == 2
    assert evento.conteudo["versao"] == 2
    assert evento.conteudo["hash"] == jornada.estado.versoes[1][1].hash


def test_gerar_de_novo_com_conteudo_igual_nao_cria_versao() -> None:
    jornada = jornada_ate(1)
    evento = jornada.gerar_de_novo(1, conteudo=dict(CAMADA_1_V1), autor=ANA, agora=instante(13))[0]
    assert evento.tipo is TipoEvento.CAMADA_GERADA_DE_NOVO
    assert evento.conteudo["versao"] == 1
    assert len(jornada.estado.versoes[1]) == 1


def test_gerar_de_novo_com_conteudo_diferente_cria_versao() -> None:
    jornada = jornada_ate(1)
    jornada.gerar_de_novo(1, conteudo=CAMADA_1_V2, autor=ANA, agora=instante(13))
    assert jornada.estado.versao_atual(1).numero == 2


def test_nao_ajusta_nem_gera_de_novo_fora_de_revisao() -> None:
    jornada = jornada_ate(1)
    jornada.aprovar_camada(1, autor=ANA, agora=instante(13))
    with pytest.raises(TransicaoInvalida):
        jornada.ajustar_camada(1, pedido="x", conteudo=CAMADA_1_V2, autor=ANA, agora=instante(14))
    with pytest.raises(TransicaoInvalida):
        jornada.gerar_de_novo(1, conteudo=CAMADA_1_V2, autor=ANA, agora=instante(14))


def test_reiniciar_camada_rodando_aumenta_a_tentativa_e_descarta_o_que_ela_produziu() -> None:
    jornada = jornada_ate(0)
    jornada.aprovar_camada(0, autor=ANA, agora=instante(2))
    jornada.iniciar_camada(1, agora=instante(10))
    jornada.registrar(TipoEvento.SUGESTAO, {"id": "S-interrompida"}, agora=instante(10))
    jornada.registrar(TipoEvento.INCERTEZA, {"texto": "interrompida"}, agora=instante(10))

    assert jornada.estado.camadas_interrompidas() == [1]
    novos = jornada.iniciar_camada(1, agora=instante(20))

    assert novos[0].tentativa == 2
    estado = jornada.estado
    assert estado.tentativas[1] == 2
    assert estado.camadas[0] is EstadoCamada.APROVADA
    assert "S-interrompida" not in estado.sugestoes
    assert (1, "interrompida") not in estado.incertezas
    assert "S0" in estado.sugestoes
    assert _reconstruida(jornada).estado == estado


def test_eventos_da_nova_tentativa_carregam_o_numero_dela() -> None:
    jornada = nova_jornada()
    jornada.iniciar_camada(0, agora=instante())
    jornada.iniciar_camada(0, agora=instante(1))
    evento = jornada.registrar(TipoEvento.AGENTE_DISSE, {"texto": "oi"}, agora=instante(1))[0]
    assert evento.tentativa == 2


# ---------------------------------------------------------------- T3: gate das regras


def test_regras_nascem_da_camada_com_status_inicial() -> None:
    regras = jornada_ate(4).estado.regras
    assert regras["R-1"].status is StatusRegra.PENDENTE
    assert regras["R-2"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert regras["R-3"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert regras["R-6"].status is StatusRegra.INATIVA


def test_gate_bloqueado_lista_as_pendentes_abaixo_de_090_da_menor_para_a_maior() -> None:
    jornada = jornada_ate(4)
    assert jornada.estado.pendencias_do_gate(4) == ["R-5", "R-4"]
    with pytest.raises(TransicaoInvalida):
        jornada.aprovar_camada(4, autor=ANA, agora=instante(45))


def test_par_em_conflito_nao_bloqueia_o_gate() -> None:
    jornada = jornada_ate(4)
    jornada.decidir_regra("R-5", DecisaoRegra.CORRIGIR, texto="Base de 30 dias corridos", autor=ANA, agora=instante(41))
    jornada.decidir_regra("R-4", DecisaoRegra.APROVAR, autor=ANA, agora=instante(42))
    assert jornada.estado.pendencias_do_gate(4) == []
    jornada.aprovar_camada(4, autor=ANA, agora=instante(43))
    assert jornada.estado.camadas[4] is EstadoCamada.APROVADA


def test_aprovar_a_camada_aprova_so_as_pendentes_de_confianca_alta() -> None:
    jornada = jornada_ate(4)
    jornada.decidir_regra("R-5", DecisaoRegra.CORRIGIR, texto="Base de 30 dias corridos", autor=ANA, agora=instante(41))
    jornada.decidir_regra("R-4", DecisaoRegra.APROVAR, autor=ANA, agora=instante(42))
    evento = jornada.aprovar_camada(4, autor=ANA, agora=instante(43))[0]
    regras = jornada.estado.regras
    assert evento.conteudo["regras_aprovadas"] == ["R-1", "R-7"]
    assert regras["R-1"].status is StatusRegra.APROVADA
    assert regras["R-5"].status is StatusRegra.CORRIGIDA
    assert regras["R-5"].texto_corrigido == "Base de 30 dias corridos"
    assert regras["R-2"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert regras["R-3"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert regras["R-6"].status is StatusRegra.INATIVA
    assert _reconstruida(jornada).estado == jornada.estado


def test_lote_aprova_so_confianca_alta_fora_de_conflito() -> None:
    jornada = jornada_ate(4)
    evento = jornada.aprovar_regras_em_lote(autor=ANA, agora=instante(41))[0]
    assert evento.tipo is TipoEvento.REGRAS_APROVADAS_EM_LOTE
    assert evento.conteudo["regras"] == ["R-1", "R-7"]
    assert jornada.estado.regras["R-2"].status is StatusRegra.DECISAO_DE_NEGOCIO
    assert jornada.estado.regras["R-4"].status is StatusRegra.PENDENTE


def test_lote_vazio_e_recusado() -> None:
    jornada = jornada_ate(4)
    jornada.aprovar_regras_em_lote(autor=ANA, agora=instante(41))
    with pytest.raises(TransicaoInvalida):
        jornada.aprovar_regras_em_lote(autor=ANA, agora=instante(42))


@pytest.mark.parametrize("regra", ["R-2", "R-6", "R-99"], ids=["conflito", "inativa", "inexistente"])
def test_nao_decide_regra_em_conflito_inativa_ou_inexistente(regra: str) -> None:
    jornada = jornada_ate(4)
    with pytest.raises(TransicaoInvalida):
        jornada.decidir_regra(regra, DecisaoRegra.APROVAR, autor=ANA, agora=instante(41))


def test_nao_decide_regra_duas_vezes_nem_corrige_sem_texto() -> None:
    jornada = jornada_ate(4)
    jornada.decidir_regra("R-4", DecisaoRegra.APROVAR, autor=ANA, agora=instante(41))
    with pytest.raises(TransicaoInvalida):
        jornada.decidir_regra("R-4", DecisaoRegra.APROVAR, autor=ANA, agora=instante(42))
    with pytest.raises(TransicaoInvalida):
        jornada.decidir_regra("R-5", DecisaoRegra.CORRIGIR, texto="  ", autor=ANA, agora=instante(42))


def test_nao_decide_regra_depois_de_aprovada_a_camada() -> None:
    jornada = jornada_ate(4)
    for regra in jornada.estado.pendencias_do_gate(4):
        jornada.decidir_regra(regra, DecisaoRegra.APROVAR, autor=ANA, agora=instante(41))
    jornada.aprovar_camada(4, autor=ANA, agora=instante(42))
    with pytest.raises(TransicaoInvalida):
        jornada.aprovar_regras_em_lote(autor=ANA, agora=instante(43))


def test_sugestao_guardada_ou_descartada_uma_vez() -> None:
    jornada = jornada_ate(1)
    jornada.decidir_sugestao("S0", guardar=True, autor=ANA, agora=instante(13))
    jornada.decidir_sugestao("S1", guardar=False, autor=ANA, agora=instante(13))
    assert jornada.estado.sugestoes == {"S0": "guardada", "S1": "descartada"}
    with pytest.raises(TransicaoInvalida):
        jornada.decidir_sugestao("S0", guardar=False, autor=ANA, agora=instante(14))
    with pytest.raises(TransicaoInvalida):
        jornada.decidir_sugestao("S9", guardar=True, autor=ANA, agora=instante(14))


def test_sem_regras_na_camada_o_gate_nao_tem_pendencias() -> None:
    assert jornada_ate(2).estado.pendencias_do_gate(2) == []
