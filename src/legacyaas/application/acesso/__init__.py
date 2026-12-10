"""Casos de uso de acesso: primeiro acesso, convites, login e sessões."""

from __future__ import annotations

import dataclasses
import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from typing import Callable
from uuid import UUID, uuid4

from legacyaas.domain.acesso import (
    DURACAO_DO_BLOQUEIO,
    TAMANHO_MINIMO_DA_SENHA,
    TENTATIVAS_ANTES_DO_BLOQUEIO,
    VALIDADE_DA_SESSAO,
    VALIDADE_DO_CONVITE,
    AcessoNegado,
    CifradorDeSenha,
    Convite,
    ConviteInvalido,
    DadosInvalidos,
    Papel,
    PrimeiroAcessoEncerrado,
    RepositorioDeAcesso,
    SenhaFraca,
    Sessao,
    Usuario,
)

MENSAGEM_DE_LOGIN_RECUSADO = "E-mail ou senha incorretos, ou acesso bloqueado por alguns minutos."


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


def _hash_do_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _email(valor: str) -> str:
    email = valor.strip().lower()
    if "@" not in email or len(email) > 254:
        raise DadosInvalidos("Informe um e-mail válido.")
    return email


def _texto(valor: str, campo: str) -> str:
    texto = valor.strip()
    if not texto or len(texto) > 120:
        raise DadosInvalidos(f"Preencha o campo {campo}.")
    return texto


def _exigir_senha_forte(senha: str) -> None:
    if len(senha) < TAMANHO_MINIMO_DA_SENHA:
        raise SenhaFraca(f"A senha precisa ter pelo menos {TAMANHO_MINIMO_DA_SENHA} caracteres.")


class ServicoDeAcesso:
    def __init__(
        self,
        repo: RepositorioDeAcesso,
        cifrador: CifradorDeSenha,
        *,
        segredo_primeiro_acesso: str | None,
        relogio: Callable[[], datetime] = _agora_utc,
    ) -> None:
        self._repo = repo
        self._cifrador = cifrador
        self._segredo = segredo_primeiro_acesso
        self._relogio = relogio
        # Conferir contra um hash qualquer quando o e-mail não existe deixa as
        # duas respostas com o mesmo tempo: o tempo não revela quem tem conta.
        self._hash_falso = cifrador.gerar(secrets.token_hex(16))

    # ------------------------------------------------------------ primeiro acesso

    def precisa_primeiro_acesso(self) -> bool:
        return self._repo.contar_usuarios() == 0

    def primeiro_acesso(self, *, segredo: str, nome: str, email: str, cargo: str, senha: str) -> Usuario:
        if not self.precisa_primeiro_acesso():
            raise PrimeiroAcessoEncerrado("A conta de administrador já existe.")
        if not self._segredo or not hmac.compare_digest(segredo.encode(), self._segredo.encode()):
            raise AcessoNegado("Senha de primeiro acesso incorreta.")
        _exigir_senha_forte(senha)
        usuario = Usuario(
            id=uuid4(),
            nome=_texto(nome, "nome"),
            email=_email(email),
            cargo=_texto(cargo, "cargo"),
            papel=Papel.ADMIN,
            senha_hash=self._cifrador.gerar(senha),
            criado_em=self._relogio(),
        )
        self._repo.salvar_usuario(usuario)
        return usuario

    # ------------------------------------------------------------ convites

    def convidar(self, admin: Usuario, *, nome: str, email: str, cargo: str, papel: Papel) -> str:
        """Devolve o token do convite. Ele só existe aqui: o banco guarda o hash."""
        self._exigir_admin(admin)
        token = secrets.token_urlsafe(32)
        agora = self._relogio()
        self._repo.salvar_convite(
            Convite(
                token_hash=_hash_do_token(token),
                email=_email(email),
                nome=_texto(nome, "nome"),
                cargo=_texto(cargo, "cargo"),
                papel=Papel(papel),
                criado_por=admin.id,
                expira_em=agora + VALIDADE_DO_CONVITE,
                criado_em=agora,
            )
        )
        return token

    def ver_convite(self, token: str) -> Convite:
        convite = self._repo.convite(_hash_do_token(token))
        if convite is None or convite.usado_em is not None or convite.expira_em <= self._relogio():
            raise ConviteInvalido("Convite inválido, já usado ou expirado.")
        return convite

    def aceitar_convite(self, token: str, senha: str) -> Usuario:
        """Cria a conta; se o e-mail já existe, redefine a senha e reativa."""
        convite = self.ver_convite(token)
        _exigir_senha_forte(senha)
        senha_hash = self._cifrador.gerar(senha)
        existente = self._repo.usuario_por_email(convite.email)
        dados = {"nome": convite.nome, "cargo": convite.cargo, "papel": convite.papel, "senha_hash": senha_hash}
        if existente:
            usuario = dataclasses.replace(existente, **dados, ativo=True, tentativas=0, bloqueado_ate=None)
        else:
            usuario = Usuario(id=uuid4(), email=convite.email, criado_em=self._relogio(), **dados)
        self._repo.salvar_usuario(usuario)
        self._repo.salvar_convite(dataclasses.replace(convite, usado_em=self._relogio()))
        return usuario

    # ------------------------------------------------------------ login e sessão

    def entrar(self, email: str, senha: str) -> str:
        agora = self._relogio()
        try:
            usuario = self._repo.usuario_por_email(_email(email))
        except DadosInvalidos:
            usuario = None
        if usuario is None or not usuario.ativo:
            self._cifrador.conferir(senha, self._hash_falso)
            raise AcessoNegado(MENSAGEM_DE_LOGIN_RECUSADO)
        if usuario.bloqueado_ate and usuario.bloqueado_ate > agora:
            raise AcessoNegado(MENSAGEM_DE_LOGIN_RECUSADO)
        if not self._cifrador.conferir(senha, usuario.senha_hash):
            tentativas = usuario.tentativas + 1
            if tentativas >= TENTATIVAS_ANTES_DO_BLOQUEIO:
                usuario = dataclasses.replace(usuario, tentativas=0, bloqueado_ate=agora + DURACAO_DO_BLOQUEIO)
            else:
                usuario = dataclasses.replace(usuario, tentativas=tentativas)
            self._repo.salvar_usuario(usuario)
            raise AcessoNegado(MENSAGEM_DE_LOGIN_RECUSADO)
        if usuario.tentativas or usuario.bloqueado_ate:
            self._repo.salvar_usuario(dataclasses.replace(usuario, tentativas=0, bloqueado_ate=None))
        return self.abrir_sessao(usuario)

    def abrir_sessao(self, usuario: Usuario) -> str:
        token = secrets.token_urlsafe(32)
        agora = self._relogio()
        self._repo.criar_sessao(
            Sessao(token_hash=_hash_do_token(token), usuario_id=usuario.id, expira_em=agora + VALIDADE_DA_SESSAO, criada_em=agora)
        )
        return token

    def usuario_da_sessao(self, token: str) -> Usuario | None:
        if not token:
            return None
        sessao = self._repo.sessao(_hash_do_token(token))
        if sessao is None or sessao.expira_em <= self._relogio():
            return None
        usuario = self._repo.usuario(sessao.usuario_id)
        return usuario if usuario and usuario.ativo else None

    def sair(self, token: str) -> None:
        if token:
            self._repo.apagar_sessao(_hash_do_token(token))

    # ------------------------------------------------------------ equipe

    def equipe(self, admin: Usuario) -> list[Usuario]:
        self._exigir_admin(admin)
        return sorted(self._repo.usuarios(), key=lambda u: (u.criado_em, u.email))

    def desativar(self, admin: Usuario, usuario_id: UUID) -> None:
        self._exigir_admin(admin)
        if usuario_id == admin.id:
            raise AcessoNegado("Você não pode desativar a própria conta.")
        usuario = self._repo.usuario(usuario_id)
        if usuario is None:
            raise DadosInvalidos("Pessoa não encontrada.")
        self._repo.salvar_usuario(dataclasses.replace(usuario, ativo=False))
        self._repo.apagar_sessoes_do_usuario(usuario_id)

    @staticmethod
    def _exigir_admin(usuario: Usuario) -> None:
        if usuario.papel is not Papel.ADMIN or not usuario.ativo:
            raise AcessoNegado("Só a administração da equipe pode fazer isso.")
