"""Exportação da jornada para JSON (spec da Fase 1, seção 7: backup)."""

from __future__ import annotations

import json
import pathlib

import pytest
from alembic import command
from sqlalchemy import text

from legacyaas.adapters.outbound.persistence.database import create_database
from legacyaas.adapters.outbound.persistence.jornada import RepositorioSqlDaJornada
from legacyaas.ferramentas.exportar import exportar, main
from tests.domain.jornada.apoio import EXECUCAO, jornada_ate
from tests.persistence.conftest import alembic


@pytest.fixture
def url(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> str:
    url = f"sqlite:///{(tmp_path / 'origem.db').as_posix()}"
    command.upgrade(alembic(url, monkeypatch), "head")
    engine = create_database(url)
    RepositorioSqlDaJornada(engine).anexar(jornada_ate(2).eventos, esperado=0)
    with engine.begin() as conexao:
        conexao.execute(
            text("INSERT INTO usuarios (id, nome, email, cargo, papel, senha_hash, ativo, tentativas, criado_em) "
                 "VALUES ('u1', 'Ana', 'ana@exemplo.test', 'Arquiteta', 'admin', 'hash-secreto', 1, 0, '2026-12-09')")
        )
    engine.dispose()
    return url


def test_exporta_execucoes_com_eventos_versoes_e_auditoria(url: str) -> None:
    engine = create_database(url)
    dados = exportar(engine)
    engine.dispose()

    [execucao] = dados["execucoes"]
    assert execucao["id"] == str(EXECUCAO)
    assert len(execucao["eventos"]) == len(jornada_ate(2).eventos)
    assert [(v["camada"], v["numero"]) for v in execucao["versoes"]] == [(0, 1), (1, 1), (2, 1)]
    assert len(execucao["auditoria"]) == 2
    assert execucao["auditoria_integra"] is True
    json.dumps(dados)  # tudo serializável


def test_nao_exporta_usuarios_nem_segredos(url: str) -> None:
    engine = create_database(url)
    texto = json.dumps(exportar(engine))
    engine.dispose()
    assert "hash-secreto" not in texto
    assert "ana@exemplo.test" not in texto


def test_comando_le_a_url_do_ambiente_e_grava_o_arquivo(
    url: str, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", url)
    destino = tmp_path / "backup.json"
    assert main([str(destino)]) == 0
    assert json.loads(destino.read_text(encoding="utf-8"))["execucoes"][0]["id"] == str(EXECUCAO)
    saida = capsys.readouterr().out
    assert "origem.db" not in saida  # a URL do banco nunca aparece
    assert "1 execução" in saida
