"""T10 da spec da Fase 1: primeiro acesso, convites, login e sessões."""

from __future__ import annotations

import pathlib

import pytest
from sqlalchemy import text

from legacyaas.adapters.outbound.persistence.database import create_database
from legacyaas.application.acesso import ServicoDeAcesso
from legacyaas.domain.acesso import (
    AcessoNegado,
    ConviteInvalido,
    Papel,
    PrimeiroAcessoEncerrado,
    SenhaFraca,
)
from tests.application.acesso.apoio import SEGREDO, SENHA_ADMIN, Relogio, banco_migrado, servico

SENHA_BETO = "senha-do-beto-456"


@pytest.fixture
def relogio() -> Relogio:
    return Relogio()


@pytest.fixture
def url(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> str:
    return banco_migrado(tmp_path, monkeypatch)


@pytest.fixture
def acesso(url: str, relogio: Relogio) -> ServicoDeAcesso:
    return servico(url, relogio)


def _admin(acesso: ServicoDeAcesso):
    return acesso.primeiro_acesso(
        segredo=SEGREDO, nome="Ana Ribeiro", email="Ana@Exemplo.test ", cargo="Arquiteta de Soluções", senha=SENHA_ADMIN
    )


def _beto(acesso: ServicoDeAcesso, admin):
    token = acesso.convidar(admin, nome="Beto", email="beto@exemplo.test", cargo="Analista", papel=Papel.ANALISTA)
    return acesso.aceitar_convite(token, SENHA_BETO)


def _linhas(url: str, sql: str) -> list:
    engine = create_database(url)
    try:
        with engine.connect() as c:
            return [tuple(r) for r in c.execute(text(sql))]
    finally:
        engine.dispose()


# ---------------------------------------------------------------- primeiro acesso


def test_primeiro_acesso_cria_a_admin_uma_unica_vez(acesso: ServicoDeAcesso) -> None:
    assert acesso.precisa_primeiro_acesso()
    admin = _admin(acesso)
    assert (admin.nome, admin.email, admin.cargo, admin.papel) == (
        "Ana Ribeiro",
        "ana@exemplo.test",
        "Arquiteta de Soluções",
        Papel.ADMIN,
    )
    assert not acesso.precisa_primeiro_acesso()
    with pytest.raises(PrimeiroAcessoEncerrado):
        _admin(acesso)


def test_primeiro_acesso_exige_o_segredo(acesso: ServicoDeAcesso) -> None:
    with pytest.raises(AcessoNegado):
        acesso.primeiro_acesso(segredo="errado", nome="X", email="x@exemplo.test", cargo="X", senha=SENHA_ADMIN)
    assert acesso.precisa_primeiro_acesso()


def test_sem_segredo_configurado_nao_ha_primeiro_acesso(url: str, relogio: Relogio) -> None:
    sem_segredo = servico(url, relogio, segredo=None)  # ACESSO_SENHA ausente
    with pytest.raises(AcessoNegado):
        sem_segredo.primeiro_acesso(segredo="", nome="X", email="x@exemplo.test", cargo="X", senha=SENHA_ADMIN)


def test_senha_curta_e_recusada(acesso: ServicoDeAcesso) -> None:
    with pytest.raises(SenhaFraca):
        acesso.primeiro_acesso(segredo=SEGREDO, nome="Ana", email="a@exemplo.test", cargo="X", senha="curta-11ch")


# ---------------------------------------------------------------- convites


def test_convite_cria_usuario_com_papel_e_cargo(acesso: ServicoDeAcesso) -> None:
    beto = _beto(acesso, _admin(acesso))
    assert (beto.nome, beto.email, beto.cargo, beto.papel, beto.ativo) == (
        "Beto",
        "beto@exemplo.test",
        "Analista",
        Papel.ANALISTA,
        True,
    )


def test_convite_vale_uma_vez(acesso: ServicoDeAcesso) -> None:
    admin = _admin(acesso)
    token = acesso.convidar(admin, nome="Beto", email="beto@exemplo.test", cargo="Analista", papel=Papel.ANALISTA)
    assert acesso.ver_convite(token).email == "beto@exemplo.test"
    acesso.aceitar_convite(token, SENHA_BETO)
    with pytest.raises(ConviteInvalido):
        acesso.aceitar_convite(token, SENHA_BETO)
    with pytest.raises(ConviteInvalido):
        acesso.ver_convite(token)


def test_convite_expira_em_72_horas(acesso: ServicoDeAcesso, relogio: Relogio) -> None:
    admin = _admin(acesso)
    token = acesso.convidar(admin, nome="Beto", email="beto@exemplo.test", cargo="Analista", papel=Papel.ANALISTA)
    relogio.avancar(hours=72, seconds=1)
    with pytest.raises(ConviteInvalido):
        acesso.aceitar_convite(token, SENHA_BETO)


def test_token_inexistente(acesso: ServicoDeAcesso) -> None:
    with pytest.raises(ConviteInvalido):
        acesso.ver_convite("nao-existe")


def test_banco_guarda_so_o_hash_do_token_e_da_senha(acesso: ServicoDeAcesso, url: str) -> None:
    admin = _admin(acesso)
    token = acesso.convidar(admin, nome="Beto", email="beto@exemplo.test", cargo="Analista", papel=Papel.ANALISTA)
    sessao = acesso.entrar("ana@exemplo.test", SENHA_ADMIN)
    tudo = str(_linhas(url, "SELECT * FROM convites") + _linhas(url, "SELECT * FROM sessoes") + _linhas(url, "SELECT * FROM usuarios"))
    assert token not in tudo
    assert sessao not in tudo
    assert SENHA_ADMIN not in tudo
    assert "scrypt$" in tudo


def test_novo_convite_para_quem_ja_existe_redefine_a_senha(acesso: ServicoDeAcesso) -> None:
    admin = _admin(acesso)
    beto = _beto(acesso, admin)
    acesso.desativar(admin, beto.id)
    token = acesso.convidar(admin, nome="Beto", email="beto@exemplo.test", cargo="Analista", papel=Papel.ANALISTA)
    acesso.aceitar_convite(token, "senha-nova-do-beto")
    with pytest.raises(AcessoNegado):
        acesso.entrar("beto@exemplo.test", SENHA_BETO)
    assert acesso.usuario_da_sessao(acesso.entrar("beto@exemplo.test", "senha-nova-do-beto")).id == beto.id


def test_so_admin_convida_e_desativa(acesso: ServicoDeAcesso) -> None:
    admin = _admin(acesso)
    beto = _beto(acesso, admin)
    with pytest.raises(AcessoNegado):
        acesso.convidar(beto, nome="C", email="c@exemplo.test", cargo="C", papel=Papel.ANALISTA)
    with pytest.raises(AcessoNegado):
        acesso.desativar(beto, admin.id)
    with pytest.raises(AcessoNegado):
        acesso.equipe(beto)
    with pytest.raises(AcessoNegado):
        acesso.desativar(admin, admin.id)  # ninguém tranca a si mesmo do lado de fora
    assert [u.email for u in acesso.equipe(admin)] == ["ana@exemplo.test", "beto@exemplo.test"]


# ---------------------------------------------------------------- login e sessão


def test_entrar_abre_sessao_de_12_horas(acesso: ServicoDeAcesso, relogio: Relogio) -> None:
    admin = _admin(acesso)
    token = acesso.entrar(" ANA@exemplo.test", SENHA_ADMIN)
    assert acesso.usuario_da_sessao(token).id == admin.id
    relogio.avancar(hours=12, seconds=1)
    assert acesso.usuario_da_sessao(token) is None


@pytest.mark.parametrize("email,senha", [("ana@exemplo.test", "senha-errada-xyz"), ("ninguem@exemplo.test", SENHA_ADMIN)])
def test_erro_de_login_tem_a_mesma_resposta(acesso: ServicoDeAcesso, email: str, senha: str) -> None:
    _admin(acesso)
    with pytest.raises(AcessoNegado) as erro:
        acesso.entrar(email, senha)
    assert str(erro.value) == "E-mail ou senha incorretos, ou acesso bloqueado por alguns minutos."


def test_cinco_erros_bloqueiam_por_15_minutos(acesso: ServicoDeAcesso, relogio: Relogio) -> None:
    _admin(acesso)
    for _ in range(5):
        with pytest.raises(AcessoNegado):
            acesso.entrar("ana@exemplo.test", "senha-errada-xyz")
    with pytest.raises(AcessoNegado):
        acesso.entrar("ana@exemplo.test", SENHA_ADMIN)  # bloqueado, mesmo com a senha certa
    relogio.avancar(minutes=15, seconds=1)
    assert acesso.entrar("ana@exemplo.test", SENHA_ADMIN)


def test_acerto_zera_as_tentativas(acesso: ServicoDeAcesso) -> None:
    _admin(acesso)
    for _ in range(4):
        with pytest.raises(AcessoNegado):
            acesso.entrar("ana@exemplo.test", "senha-errada-xyz")
    acesso.entrar("ana@exemplo.test", SENHA_ADMIN)
    for _ in range(4):
        with pytest.raises(AcessoNegado):
            acesso.entrar("ana@exemplo.test", "senha-errada-xyz")
    assert acesso.entrar("ana@exemplo.test", SENHA_ADMIN)


def test_sair_encerra_a_sessao(acesso: ServicoDeAcesso) -> None:
    _admin(acesso)
    token = acesso.entrar("ana@exemplo.test", SENHA_ADMIN)
    acesso.sair(token)
    assert acesso.usuario_da_sessao(token) is None
    acesso.sair(token)  # sair de novo não é erro


def test_desativado_perde_as_sessoes_e_nao_entra(acesso: ServicoDeAcesso) -> None:
    admin = _admin(acesso)
    beto = _beto(acesso, admin)
    token = acesso.entrar("beto@exemplo.test", SENHA_BETO)
    acesso.desativar(admin, beto.id)
    assert acesso.usuario_da_sessao(token) is None
    with pytest.raises(AcessoNegado):
        acesso.entrar("beto@exemplo.test", SENHA_BETO)


def test_token_de_sessao_desconhecido(acesso: ServicoDeAcesso) -> None:
    assert acesso.usuario_da_sessao("qualquer") is None
    assert acesso.usuario_da_sessao("") is None
