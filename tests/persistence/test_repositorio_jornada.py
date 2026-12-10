"""Repositório da jornada em SQLite e Postgres (spec da Fase 1: T8, parte do banco, e seção 4.3)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from legacyaas.adapters.outbound.persistence.jornada import RepositorioSqlDaJornada
from legacyaas.domain.jornada import DecisaoRegra, Jornada, TipoEvento
from legacyaas.domain.jornada.auditoria import auditar, verificar_cadeia
from legacyaas.domain.jornada.portas import ConflitoDeConcorrencia, RepositorioDaJornada
from tests.domain.jornada.apoio import ANA, CAMADA_1_V1, CAMADA_1_V2, EXECUCAO, instante, jornada_ate, nova_jornada


def _salvar(repo: RepositorioSqlDaJornada, jornada: Jornada) -> None:
    repo.anexar(jornada.eventos, esperado=0)


def test_implementa_a_porta(banco: Engine) -> None:
    assert isinstance(RepositorioSqlDaJornada(banco), RepositorioDaJornada)


def test_salvar_e_carregar_da_o_mesmo_estado(banco: Engine) -> None:
    jornada = jornada_ate(4)
    jornada.decidir_regra("R-5", DecisaoRegra.CORRIGIR, texto="Base de 30 dias corridos", autor=ANA, agora=instante(41))
    repo = RepositorioSqlDaJornada(banco)
    _salvar(repo, jornada)

    carregada = RepositorioSqlDaJornada(banco).carregar(EXECUCAO)
    assert carregada is not None
    assert carregada.eventos == jornada.eventos
    assert carregada.estado == jornada.estado


def test_datas_voltam_com_fuso_e_microssegundos(banco: Engine) -> None:
    quando = datetime(2026, 12, 9, 14, 0, 7, 123456, tzinfo=timezone.utc)
    jornada = Jornada.iniciar(EXECUCAO, fonte="exemplo", modo="demonstracao", autor=ANA, agora=quando)
    repo = RepositorioSqlDaJornada(banco)
    _salvar(repo, jornada)
    assert repo.eventos(EXECUCAO)[0].quando == quando


def test_execucao_inexistente(banco: Engine) -> None:
    assert RepositorioSqlDaJornada(banco).carregar(EXECUCAO) is None
    assert RepositorioSqlDaJornada(banco).mais_recente() is None


def test_anexar_em_partes_e_ler_desde_um_ponto(banco: Engine) -> None:
    repo = RepositorioSqlDaJornada(banco)
    jornada = jornada_ate(0)
    _salvar(repo, jornada)
    ultimo = jornada.estado.ultimo_seq
    novos = jornada.aprovar_camada(0, autor=ANA, agora=instante(5))
    repo.anexar(novos, esperado=ultimo)

    assert [e.seq for e in repo.eventos(EXECUCAO, desde=ultimo)] == [ultimo + 1]
    assert repo.eventos(EXECUCAO, desde=ultimo + 1) == []


def test_numero_esperado_desatualizado_e_recusado_sem_gravar_nada(banco: Engine) -> None:
    repo = RepositorioSqlDaJornada(banco)
    jornada = jornada_ate(0)
    _salvar(repo, jornada)
    total = len(repo.eventos(EXECUCAO))

    outra_aba = Jornada.reconstruir(repo.eventos(EXECUCAO))
    repo.anexar(jornada.aprovar_camada(0, autor=ANA, agora=instante(5)), esperado=total)
    atrasados = outra_aba.registrar(TipoEvento.PERGUNTA, {"texto": "oi"}, autor=ANA, agora=instante(6))

    with pytest.raises(ConflitoDeConcorrencia):
        repo.anexar(atrasados, esperado=total)
    assert len(repo.eventos(EXECUCAO)) == total + 1


def test_versoes_sao_gravadas_e_lidas(banco: Engine) -> None:
    jornada = jornada_ate(1)
    jornada.ajustar_camada(1, pedido="Separe impostos", conteudo=CAMADA_1_V2, autor=ANA, agora=instante(13))
    repo = RepositorioSqlDaJornada(banco)
    _salvar(repo, jornada)

    v1, v2 = repo.versao(EXECUCAO, 1, 1), repo.versao(EXECUCAO, 1, 2)
    assert (v1.conteudo, v2.conteudo) == (CAMADA_1_V1, CAMADA_1_V2)
    assert v2.hash == jornada.estado.versoes[1][1].hash
    assert repo.versao(EXECUCAO, 1, 3) is None


def test_auditoria_gravada_igual_a_calculada_e_integra(banco: Engine) -> None:
    jornada = jornada_ate(2)
    repo = RepositorioSqlDaJornada(banco)
    repo.anexar(jornada.eventos[:10], esperado=0)
    repo.anexar(jornada.eventos[10:], esperado=10)

    gravada = repo.auditoria(EXECUCAO)
    assert gravada == auditar(jornada.eventos)
    assert len(gravada) == 2
    assert verificar_cadeia(gravada).integra


@pytest.mark.parametrize("comando", ["UPDATE {t} SET autor = 'intruso'", "DELETE FROM {t}"])
@pytest.mark.parametrize("tabela", ["auditoria", "eventos"])
def test_eventos_e_auditoria_so_aceitam_inclusao(banco: Engine, tabela: str, comando: str) -> None:
    _salvar(RepositorioSqlDaJornada(banco), jornada_ate(1))
    with pytest.raises(SQLAlchemyError):
        with banco.begin() as conexao:
            conexao.execute(text(comando.format(t=tabela)))
    assert verificar_cadeia(RepositorioSqlDaJornada(banco).auditoria(EXECUCAO)).integra


def test_repositorio_nao_oferece_alterar_nem_apagar() -> None:
    publicos = {n for n in dir(RepositorioSqlDaJornada) if not n.startswith("_")}
    assert not {n for n in publicos if any(p in n for p in ("apagar", "remover", "alterar", "atualizar", "delete", "update"))}


def test_mais_recente_e_execucoes_em_andamento(banco: Engine) -> None:
    from uuid import UUID

    repo = RepositorioSqlDaJornada(banco)
    _salvar(repo, jornada_ate(1))

    outra = UUID("00000000-0000-0000-0000-000000000002")
    segunda = Jornada.iniciar(outra, fonte="exemplo", modo="demonstracao", autor=ANA, agora=instante(30))
    _salvar(repo, segunda)

    assert repo.mais_recente() == outra
    assert set(repo.em_andamento()) == {EXECUCAO, outra}


def test_concluida_sai_das_em_andamento(banco: Engine) -> None:
    repo = RepositorioSqlDaJornada(banco)
    jornada = jornada_ate(5)
    jornada.aprovar_camada(5, autor=ANA, agora=instante(60))
    _salvar(repo, jornada)
    assert repo.em_andamento() == []


def test_reinicio_recomeca_a_camada_rodando_na_tentativa_seguinte(banco: Engine) -> None:
    """T8, parte do banco: o estado sobrevive a um processo novo."""
    jornada = jornada_ate(0)
    jornada.aprovar_camada(0, autor=ANA, agora=instante(2))
    jornada.iniciar_camada(1, agora=instante(10))
    jornada.registrar(TipoEvento.SUGESTAO, {"id": "S-meio"}, agora=instante(10))
    _salvar(RepositorioSqlDaJornada(banco), jornada)

    # "Servidor reiniciado": repositório novo, nada em memória.
    repo = RepositorioSqlDaJornada(banco)
    retomada = repo.carregar(repo.em_andamento()[0])
    assert retomada.estado.camadas_interrompidas() == [1]
    ultimo = retomada.estado.ultimo_seq
    repo.anexar(retomada.iniciar_camada(1, agora=instante(20)), esperado=ultimo)

    final = repo.carregar(EXECUCAO)
    assert final.estado.tentativas[1] == 2
    assert "S-meio" not in final.estado.sugestoes
    assert final.estado.versao_aprovada == {0: 1}


def test_execucao_sem_evento_inicial_e_recusada(banco: Engine) -> None:
    jornada = nova_jornada()
    jornada.iniciar_camada(0, agora=instante(1))
    with pytest.raises(ValueError):
        RepositorioSqlDaJornada(banco).anexar(jornada.eventos[1:], esperado=1)
