"""T8 no banco de verdade (SQLite sempre; Postgres no CI): reiniciar não perde nada."""

from __future__ import annotations

import asyncio

from sqlalchemy import Engine

from legacyaas.adapters.outbound.persistence.jornada import RepositorioSqlDaJornada
from legacyaas.application.jornada import ServicoDaJornada
from legacyaas.domain.jornada import EstadoCamada, TipoEvento
from legacyaas.domain.jornada.auditoria import verificar_cadeia
from tests.application.jornada.apoio import PROVEDOR, Relogio, interrompida_na_camada_2


def _servico(banco: Engine) -> ServicoDaJornada:
    relogio = Relogio()
    return ServicoDaJornada(RepositorioSqlDaJornada(banco), PROVEDOR, agora=relogio.agora, esperar=relogio.esperar)


def test_t8_servidor_reiniciado_recomeca_a_camada_sem_tocar_nas_aprovadas(banco: Engine) -> None:
    repo = RepositorioSqlDaJornada(banco)
    execucao = interrompida_na_camada_2(repo)
    aprovacoes = [e for e in repo.eventos(execucao) if e.tipo is TipoEvento.CAMADA_APROVADA]
    auditoria_antes = repo.auditoria(execucao)

    async def reiniciar():
        servico = _servico(banco)  # processo novo: nada em memória
        retomadas = await servico.retomar()
        await servico.ocioso()
        return retomadas

    assert asyncio.run(reiniciar()) == [execucao]

    jornada = RepositorioSqlDaJornada(banco).carregar(execucao)
    assert jornada.estado.camadas[2] is EstadoCamada.EM_REVISAO
    assert jornada.estado.tentativas[2] == 2
    assert [e for e in repo.eventos(execucao) if e.tipo is TipoEvento.CAMADA_APROVADA] == aprovacoes
    assert repo.auditoria(execucao) == auditoria_antes
    assert verificar_cadeia(repo.auditoria(execucao)).integra
