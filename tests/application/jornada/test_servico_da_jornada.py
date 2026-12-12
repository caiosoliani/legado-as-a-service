"""Casos de uso da jornada: T7 e T8 da spec da Fase 1, mais o comportamento das decisões 9 a 11.

O serviço roda o agente em tarefas asyncio. O relógio de teste não espera de
verdade, mas registra cada pausa pedida; `ocioso()` aguarda o agente terminar.
"""

from __future__ import annotations

import asyncio
from uuid import UUID

import pytest

from legacyaas.application.jornada import AgenteOcupado, EventoDesatualizado, ExecucaoNaoEncontrada
from legacyaas.domain.jornada import AGENTE, DecisaoRegra, EstadoCamada, TipoEvento, TransicaoInvalida
from tests.application.jornada.apoio import ANA, BETO, interrompida_na_camada_2, montar

T = TipoEvento


def rodar(coro):
    return asyncio.run(coro)


async def ate_revisao(servico, camada: int, *, velocidade: float = 1) -> UUID:
    """Execução nova com as camadas anteriores aprovadas e `camada` em revisão."""
    execucao = await servico.iniciar(autor=ANA, velocidade=velocidade)
    await servico.ocioso()
    for n in range(camada):
        for regra in servico.estado(execucao).pendencias_do_gate(n):
            await servico.decidir_regra(execucao, regra, DecisaoRegra.APROVAR, autor=ANA, visto=_visto(servico, execucao))
        await servico.aprovar(execucao, n, autor=ANA, visto=_visto(servico, execucao))
        await servico.ocioso()
    return execucao


def _visto(servico, execucao: UUID) -> int:
    return servico.estado(execucao).ultimo_seq


def _tipos(repo, execucao: UUID, desde: int = 0) -> list[TipoEvento]:
    return [e.tipo for e in repo.eventos(execucao, desde)]


# ------------------------------------------------------------ iniciar e avançar


def test_iniciar_grava_a_velocidade_e_roda_a_camada_0() -> None:
    async def caso():
        servico, repo, _, avisos = montar()
        execucao = await servico.iniciar(autor=ANA, velocidade=2)
        await servico.ocioso()
        estado = servico.estado(execucao)
        assert estado.velocidade == 2
        assert estado.camadas[0] is EstadoCamada.EM_REVISAO
        tipos = _tipos(repo, execucao)
        assert tipos[:3] == [T.EXECUCAO_INICIADA, T.CAMADA_INICIADA, T.AGENTE_DISSE]
        assert tipos[-1] is T.CAMADA_PRONTA
        assert [e.seq for e in avisos.recebidos] == list(range(1, len(tipos) + 1))
        assert servico.mais_recente() == execucao

    rodar(caso())


def test_pausas_seguem_o_roteiro_divididas_pela_velocidade() -> None:
    async def caso():
        servico, _, relogio, _ = montar()
        await servico.iniciar(autor=ANA, velocidade=2)
        await servico.ocioso()
        # Camada 0: Detect 700, Redact 1300, Index 1100 (o resto não pausa).
        assert [ms for ms in relogio.esperas if ms] == [350, 650, 550]

    rodar(caso())


def test_a_pausa_vai_no_evento_para_a_tela_animar() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await servico.iniciar(autor=ANA)
        await servico.ocioso()
        detect = next(e for e in repo.eventos(execucao) if e.tipo is T.FERRAMENTA)
        assert detect.conteudo["pausa_ms"] == 700
        assert detect.autor == AGENTE

    rodar(caso())


@pytest.mark.parametrize(("aprovada", "pausa"), [(0, 700), (1, 2300), (2, 2300), (3, 700)])
def test_aprovar_inicia_a_proxima_camada_depois_da_pausa_do_croqui(aprovada, pausa) -> None:
    async def caso():
        servico, repo, relogio, _ = montar()
        execucao = await ate_revisao(servico, aprovada)
        antes = len(relogio.esperas)
        visto = _visto(servico, execucao)
        for regra in servico.estado(execucao).pendencias_do_gate(aprovada):
            await servico.decidir_regra(execucao, regra, DecisaoRegra.APROVAR, autor=ANA, visto=visto)
        await servico.aprovar(execucao, aprovada, autor=ANA, visto=_visto(servico, execucao))
        await servico.ocioso()
        assert relogio.esperas[antes] == pausa
        estado = servico.estado(execucao)
        assert estado.camadas[aprovada] is EstadoCamada.APROVADA
        assert estado.camadas[aprovada + 1] is EstadoCamada.EM_REVISAO
        aprovacao = next(e for e in repo.eventos(execucao) if e.tipo is T.CAMADA_APROVADA and e.camada == aprovada)
        assert aprovacao.autor == ANA

    rodar(caso())


def test_aprovar_a_ultima_conclui_e_o_agente_anuncia() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 5)
        await servico.aprovar(execucao, 5, autor=BETO, visto=_visto(servico, execucao))
        await servico.ocioso()
        assert servico.estado(execucao).concluida
        ultimos = repo.eventos(execucao)[-2:]
        assert [e.tipo for e in ultimos] == [T.EXECUCAO_CONCLUIDA, T.AGENTE_DISSE]
        assert ultimos[1].conteudo["texto"].startswith("**Mapeamento concluído.**")

    rodar(caso())


def test_camada_5_guarda_no_backlog_o_que_ninguem_decidiu() -> None:
    """Pendência registrada na spec: no croqui, o Consolidate guarda as sugestões abertas."""

    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 4)
        await servico.decidir_sugestao(execucao, "S2", guardar=False, autor=ANA, visto=_visto(servico, execucao))
        visto = _visto(servico, execucao)
        for regra in servico.estado(execucao).pendencias_do_gate(4):
            await servico.decidir_regra(execucao, regra, DecisaoRegra.APROVAR, autor=ANA, visto=visto)
            visto = _visto(servico, execucao)
        await servico.aprovar(execucao, 4, autor=ANA, visto=visto)
        await servico.ocioso()

        sugestoes = servico.estado(execucao).sugestoes
        assert sugestoes["S2"] == "descartada"
        assert {s for s, d in sugestoes.items() if d == "guardada"} == {"S1", "S3", "S4", "S5", "S6", "S7"}
        automaticas = [e for e in repo.eventos(execucao) if e.tipo is T.SUGESTAO_DECIDIDA and e.autor == AGENTE]
        assert len(automaticas) == 6
        consolidar = next(e for e in repo.eventos(execucao) if e.conteudo.get("nome") == "Consolidate")
        assert consolidar.conteudo["argumento"] == "6 sugestões não descartadas"

    rodar(caso())


# ------------------------------------------------------------ T7 e decisão 9: quem chegou antes


def test_t7_acao_depois_de_acao_de_outra_pessoa_e_recusada() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 1)
        visto_da_aba = _visto(servico, execucao)
        await servico.decidir_sugestao(execucao, "S1", guardar=True, autor=BETO, visto=visto_da_aba)
        total = len(repo.eventos(execucao))
        with pytest.raises(EventoDesatualizado):
            await servico.aprovar(execucao, 1, autor=ANA, visto=visto_da_aba)
        assert len(repo.eventos(execucao)) == total

    rodar(caso())


def test_t7_acao_sem_ter_visto_o_gate_abrir_e_recusada() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await servico.iniciar(autor=ANA)
        visto_antes_da_camada = _visto(servico, execucao)
        await servico.ocioso()
        with pytest.raises(EventoDesatualizado):
            await servico.aprovar(execucao, 0, autor=ANA, visto=visto_antes_da_camada)

    rodar(caso())


def test_falas_do_agente_nao_tornam_a_aba_desatualizada() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 1)
        await servico.perguntar(execucao, "Onde está a tarifa?", autor=ANA, visto=_visto(servico, execucao))
        visto_da_pergunta = _visto(servico, execucao)
        await servico.ocioso()
        assert _tipos(repo, execucao, visto_da_pergunta) == [T.FERRAMENTA, T.AGENTE_DISSE]
        await servico.aprovar(execucao, 1, autor=ANA, visto=visto_da_pergunta)

    rodar(caso())


def test_numero_de_evento_do_futuro_e_recusado() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 0)
        with pytest.raises(EventoDesatualizado):
            await servico.aprovar(execucao, 0, autor=ANA, visto=_visto(servico, execucao) + 5)

    rodar(caso())


def test_execucao_inexistente() -> None:
    async def caso():
        servico, _, _, _ = montar()
        with pytest.raises(ExecucaoNaoEncontrada):
            await servico.aprovar(UUID(int=99), 0, autor=ANA, visto=0)
        with pytest.raises(ExecucaoNaoEncontrada):
            servico.estado(UUID(int=99))

    rodar(caso())


def test_transicao_invalida_vem_do_dominio() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 4)
        with pytest.raises(TransicaoInvalida):
            await servico.aprovar(execucao, 4, autor=ANA, visto=_visto(servico, execucao))

    rodar(caso())


# ------------------------------------------------------------ decisão 11: agente trabalhando


def test_enquanto_o_agente_ajusta_o_gate_fica_fechado() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 1)
        await servico.ajustar(execucao, 1, "Separe Tributos em IOF e CPMF", autor=ANA, visto=_visto(servico, execucao))
        visto = _visto(servico, execucao)
        for acao in (
            servico.aprovar(execucao, 1, autor=ANA, visto=visto),
            servico.gerar_de_novo(execucao, 1, autor=ANA, visto=visto),
            servico.ajustar(execucao, 1, "outro", autor=ANA, visto=visto),
        ):
            with pytest.raises(AgenteOcupado):
                await acao
        await servico.ocioso()
        await servico.aprovar(execucao, 1, autor=ANA, visto=_visto(servico, execucao))

    rodar(caso())


def test_enquanto_a_camada_roda_aprovar_responde_ocupado() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await servico.iniciar(autor=ANA)
        with pytest.raises(AgenteOcupado):
            await servico.aprovar(execucao, 0, autor=ANA, visto=_visto(servico, execucao))
        await servico.ocioso()

    rodar(caso())


# ------------------------------------------------------------ ajustes, gerar de novo, regras, conversa


def test_ajuste_principal_cria_a_v2_com_a_pessoa_como_autora() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 1)
        visto = _visto(servico, execucao)
        await servico.ajustar(execucao, 1, "Separe Tributos em IOF e CPMF", autor=ANA, visto=visto)
        await servico.ocioso()
        novos = repo.eventos(execucao, visto)
        assert novos[0].tipo is T.PERGUNTA and novos[0].autor == ANA
        assert novos[0].conteudo == {"texto": "Separe Tributos em IOF e CPMF", "ajuste": 1}
        ajustada = novos[-1]
        assert ajustada.tipo is T.CAMADA_AJUSTADA and ajustada.autor == ANA
        assert ajustada.conteudo["versao"] == 2
        diferencas = servico.diferencas(execucao, 1, de=1, para=2)
        assert sorted(i.id for i in diferencas.entrou) == ["CPMF", "IOF"]

    rodar(caso())


def test_ajuste_nao_roteirizado_responde_e_nao_cria_versao() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 1)
        visto = _visto(servico, execucao)
        await servico.ajustar(execucao, 1, "Junte Compensação e Movimentação", autor=ANA, visto=visto)
        await servico.ocioso()
        assert _tipos(repo, execucao, visto) == [T.PERGUNTA, T.AGENTE_DISSE]
        assert servico.estado(execucao).versao_atual(1).numero == 1

    rodar(caso())


def test_gerar_de_novo_registra_e_mantem_a_versao() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 2)
        visto = _visto(servico, execucao)
        await servico.gerar_de_novo(execucao, 2, autor=ANA, visto=visto)
        await servico.ocioso()
        assert _tipos(repo, execucao, visto) == [T.FERRAMENTA, T.AGENTE_DISSE, T.CAMADA_GERADA_DE_NOVO]
        assert repo.eventos(execucao)[-1].conteudo["nova"] is False

    rodar(caso())


def test_corrigir_regra_registra_a_decisao_e_o_agente_propaga() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 4)
        visto = _visto(servico, execucao)
        await servico.decidir_regra(
            execucao, "RN-207", DecisaoRegra.CORRIGIR, autor=ANA, visto=visto, texto="Base de 30 dias corridos."
        )
        await servico.ocioso()
        novos = repo.eventos(execucao, visto)
        assert [e.tipo for e in novos] == [T.REGRA_DECIDIDA, T.FERRAMENTA, T.AGENTE_DISSE]
        assert novos[1].conteudo["resultado"] == "2 fluxos · 1 sugestão"

    rodar(caso())


def test_aprovar_regras_em_lote() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 4)
        await servico.aprovar_regras_em_lote(execucao, autor=ANA, visto=_visto(servico, execucao))
        aprovadas = [r for r, x in servico.estado(execucao).regras.items() if x.status.value == "aprovada"]
        assert sorted(aprovadas) == ["RN-031", "RN-040", "RN-150", "RN-212"]

    rodar(caso())


def test_pergunta_sem_evidencia_vira_incerteza_da_camada_ativa() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 2)
        await servico.perguntar(execucao, "Qual é a cor do servidor?", autor=ANA, visto=_visto(servico, execucao))
        await servico.ocioso()
        assert servico.estado(execucao).incertezas[-1] == (2, "Qual é a cor do servidor?")

    rodar(caso())


def test_pergunta_ao_especialista_fica_aguardando() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 1)
        texto = "A fronteira entre Compensação e Movimentação foi inferida pelo prefixo dos nomes"
        await servico.perguntar_especialista(execucao, texto, autor=ANA, visto=_visto(servico, execucao))
        assert servico.estado(execucao).perguntas_especialista == [texto]

    rodar(caso())


def test_gerar_convivencia() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = await ate_revisao(servico, 5)
        visto = _visto(servico, execucao)
        await servico.gerar_convivencia(execucao, autor=ANA, visto=visto)
        await servico.ocioso()
        assert _tipos(repo, execucao, visto) == [T.CONVIVENCIA_GERADA, T.AGENTE_DISSE]

    rodar(caso())


# ------------------------------------------------------------ T8: servidor reiniciado


def test_t8_camada_interrompida_recomeca_na_tentativa_seguinte() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        execucao = interrompida_na_camada_2(repo)
        aprovacoes_antes = [e for e in repo.eventos(execucao) if e.tipo is T.CAMADA_APROVADA]

        assert await servico.retomar() == [execucao]
        await servico.ocioso()

        estado = servico.estado(execucao)
        assert estado.camadas[2] is EstadoCamada.EM_REVISAO
        assert estado.tentativas[2] == 2
        assert [e for e in repo.eventos(execucao) if e.tipo is T.CAMADA_APROVADA] == aprovacoes_antes
        assert sorted(estado.sugestoes) == ["S1", "S2", "S3", "S4"]
        assert [n for n, _ in estado.incertezas].count(2) == 2

    rodar(caso())


def test_t8_camada_liberada_sem_comecar_tambem_comeca() -> None:
    async def caso():
        servico, repo, _, _ = montar()
        primeiro, _, _, _ = montar(repo)
        execucao = await ate_revisao(primeiro, 0)
        # Aprova direto no domínio, como se o servidor caísse antes de iniciar a camada 1.
        jornada = repo.carregar(execucao)
        visto = jornada.estado.ultimo_seq
        repo.anexar(jornada.aprovar_camada(0, autor=ANA, agora=jornada.eventos[-1].quando), esperado=visto)

        assert await servico.retomar() == [execucao]
        await servico.ocioso()
        assert servico.estado(execucao).camadas[1] is EstadoCamada.EM_REVISAO

    rodar(caso())


def test_t8_retomar_sem_nada_em_andamento() -> None:
    async def caso():
        servico, _, _, _ = montar()
        assert await servico.retomar() == []

    rodar(caso())


# ------------------------------------------------------------ leitura


def test_auditoria_traz_as_decisoes_e_confere() -> None:
    async def caso():
        servico, _, _, _ = montar()
        execucao = await ate_revisao(servico, 2)
        registros = servico.auditoria(execucao)
        assert [r.acao for r in registros] == ["camada_aprovada", "camada_aprovada"]
        assert servico.verificar_auditoria(execucao).integra

    rodar(caso())


def test_fonte_vem_do_provedor() -> None:
    servico, _, _, _ = montar()
    assert servico.fonte()["nome"] == "SIGECC"
