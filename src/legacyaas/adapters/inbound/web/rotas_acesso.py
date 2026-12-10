"""Rotas de login, primeiro acesso, convite e equipe (spec da Fase 1, seção 4.7)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from legacyaas.adapters.inbound.web import paginas
from legacyaas.adapters.inbound.web.sessao import COOKIE_DE_SESSAO
from legacyaas.application.acesso import MENSAGEM_DE_LOGIN_RECUSADO, ServicoDeAcesso
from legacyaas.domain.acesso import (
    TAMANHO_MINIMO_DA_SENHA,
    VALIDADE_DA_SESSAO,
    AcessoNegado,
    ConviteInvalido,
    DadosInvalidos,
    Papel,
    PrimeiroAcessoEncerrado,
    SenhaFraca,
    Usuario,
)


# Mensagens fixas por tipo de erro: nenhum texto de exceção chega à tela.
_SENHA_CURTA = f"A senha precisa ter pelo menos {TAMANHO_MINIMO_DA_SENHA} caracteres."
_DADOS_INVALIDOS = "Confira o nome, o cargo, o e-mail e o papel."
_SEGREDO_ERRADO = "Senha de primeiro acesso incorreta."


def _mensagem(erro: Exception) -> str:
    return _SENHA_CURTA if isinstance(erro, SenhaFraca) else _DADOS_INVALIDOS


def criar_rotas_de_acesso(servico: ServicoDeAcesso, *, cookie_seguro: bool) -> APIRouter:
    rotas = APIRouter(include_in_schema=False)

    def com_sessao(token: str) -> Response:
        resposta = RedirectResponse("/", status_code=303)
        resposta.set_cookie(
            COOKIE_DE_SESSAO,
            token,
            max_age=int(VALIDADE_DA_SESSAO.total_seconds()),
            httponly=True,
            samesite="lax",
            secure=cookie_seguro,
            path="/",
        )
        return resposta

    def entrar_com(usuario: Usuario) -> Response:
        return com_sessao(servico.abrir_sessao(usuario))

    def html(conteudo: str, status: int = 200) -> HTMLResponse:
        return HTMLResponse(conteudo, status_code=status, headers={"Cache-Control": "no-store"})

    # ------------------------------------------------------------ login

    @rotas.get("/entrar")
    def pagina_entrar() -> HTMLResponse:
        return html(paginas.entrar())

    @rotas.post("/entrar")
    def entrar(email: str = Form(""), senha: str = Form("")) -> Response:
        try:
            token = servico.entrar(email, senha)
        except AcessoNegado:
            return html(paginas.entrar(MENSAGEM_DE_LOGIN_RECUSADO, email), 401)
        return com_sessao(token)

    @rotas.post("/sair")
    def sair(request: Request) -> Response:
        servico.sair(request.cookies.get(COOKIE_DE_SESSAO, ""))
        resposta = RedirectResponse("/entrar", status_code=303)
        resposta.delete_cookie(COOKIE_DE_SESSAO, path="/", httponly=True, samesite="lax", secure=cookie_seguro)
        return resposta

    # ------------------------------------------------------------ primeiro acesso

    @rotas.get("/primeiro-acesso")
    def pagina_primeiro_acesso() -> HTMLResponse:
        if not servico.precisa_primeiro_acesso():
            return html(paginas.entrar(), 404)
        return html(paginas.primeiro_acesso())

    @rotas.post("/primeiro-acesso")
    def primeiro_acesso(
        segredo: str = Form(""), nome: str = Form(""), email: str = Form(""), cargo: str = Form(""), senha: str = Form("")
    ) -> Response:
        dados = {"nome": nome, "email": email, "cargo": cargo}
        try:
            usuario = servico.primeiro_acesso(segredo=segredo, senha=senha, **dados)
        except PrimeiroAcessoEncerrado:
            return html(paginas.entrar(), 404)
        except AcessoNegado:
            return html(paginas.primeiro_acesso(_SEGREDO_ERRADO, **dados), 403)
        except (SenhaFraca, DadosInvalidos) as erro:
            return html(paginas.primeiro_acesso(_mensagem(erro), **dados), 422)
        return entrar_com(usuario)

    # ------------------------------------------------------------ convite

    @rotas.get("/convite/{token}")
    def pagina_convite(token: str) -> HTMLResponse:
        try:
            c = servico.ver_convite(token)
        except ConviteInvalido:
            return html(paginas.convite_invalido(), 410)
        return html(paginas.convite(c.nome, c.email, c.cargo))

    @rotas.post("/convite/{token}")
    def aceitar_convite(token: str, senha: str = Form("")) -> Response:
        try:
            c = servico.ver_convite(token)
            usuario = servico.aceitar_convite(token, senha)
        except ConviteInvalido:
            return html(paginas.convite_invalido(), 410)
        except SenhaFraca:
            return html(paginas.convite(c.nome, c.email, c.cargo, _SENHA_CURTA), 422)
        return entrar_com(usuario)

    # ------------------------------------------------------------ equipe

    @rotas.get("/equipe")
    def pagina_equipe(request: Request) -> HTMLResponse:
        admin = request.state.usuario
        try:
            return html(paginas.equipe(admin, servico.equipe(admin)))
        except AcessoNegado:
            return html(paginas.proibido(), 403)

    @rotas.post("/equipe/convites")
    def convidar(
        request: Request, nome: str = Form(""), email: str = Form(""), cargo: str = Form(""), papel: str = Form("")
    ) -> HTMLResponse:
        admin = request.state.usuario
        try:
            token = servico.convidar(admin, nome=nome, email=email, cargo=cargo, papel=Papel(papel))
        except AcessoNegado:
            return html(paginas.proibido(), 403)
        except ValueError:  # DadosInvalidos ou papel desconhecido
            return html(paginas.equipe(admin, servico.equipe(admin), erro=_DADOS_INVALIDOS), 422)
        # Atrás do proxy do Render o app vê http; o endereço público é https.
        esquema = "https" if cookie_seguro else request.url.scheme
        link = f"{esquema}://{request.headers.get('host')}/convite/{token}"
        return html(paginas.equipe(admin, servico.equipe(admin), link=link))

    @rotas.post("/equipe/{usuario_id}/desativar")
    def desativar(request: Request, usuario_id: UUID) -> Response:
        try:
            servico.desativar(request.state.usuario, usuario_id)
        except AcessoNegado:
            return html(paginas.proibido(), 403)
        except DadosInvalidos:
            return html(paginas.proibido(), 404)
        return RedirectResponse("/equipe", status_code=303)

    return rotas
