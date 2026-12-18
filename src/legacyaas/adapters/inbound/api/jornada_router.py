"""Rotas REST e SSE da jornada (spec da Fase 1, seção 4.8, e decisões 9 a 12).

Toda ação recebe `ultimo_evento`, o número do último evento que a aba viu, e
devolve o número atual. O SSE manda primeiro o que falta desde `Last-Event-ID`
e depois cada evento novo, com um comentário a cada 15 s para a conexão não cair.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, AsyncIterator, Awaitable, Callable, Literal, Sequence
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from legacyaas.application.jornada import (
    AgenteOcupado,
    EventoDesatualizado,
    ExecucaoNaoEncontrada,
    ServicoDaJornada,
    VersaoNaoEncontrada,
)
from legacyaas.domain.jornada import DecisaoRegra, Evento, TransicaoInvalida

AUTOR_LOCAL = "local"
"""Autor quando o app roda sem login, o que só é permitido no ambiente local."""

NomeDoAutor = Callable[[str], "tuple[str, str] | None"]


@dataclass(frozen=True)
class OpcoesSSE:
    ping_s: float = 15
    max_pings: int | None = None
    """Só para testes: encerra o fluxo depois de tantos pings sem evento novo."""


class CanalDeEventos:
    """Entrega os eventos gravados a quem acompanha cada execução pelo SSE. Vive em memória."""

    def __init__(self) -> None:
        self._filas: dict[UUID, set[asyncio.Queue[Evento]]] = {}

    def assinar(self, execucao_id: UUID) -> asyncio.Queue[Evento]:
        fila: asyncio.Queue[Evento] = asyncio.Queue()
        self._filas.setdefault(execucao_id, set()).add(fila)
        return fila

    def cancelar(self, execucao_id: UUID, fila: asyncio.Queue[Evento]) -> None:
        self._filas.get(execucao_id, set()).discard(fila)

    def publicar(self, eventos: Sequence[Evento]) -> None:
        for evento in eventos:
            for fila in self._filas.get(evento.execucao_id, set()):
                fila.put_nowait(evento)


# ------------------------------------------------------------ corpos das requisições


class Iniciar(BaseModel):
    velocidade: float = Field(default=1, gt=0, le=8)


class Acao(BaseModel):
    ultimo_evento: int = Field(ge=0)


class Ajuste(Acao):
    pedido: str = Field(min_length=1, max_length=2000)


class Texto(Acao):
    texto: str = Field(min_length=1, max_length=2000)


class DecisaoDeRegra(Acao):
    decisao: Literal["aprovar", "corrigir"]
    texto: str | None = Field(default=None, max_length=2000)


class DecisaoDeSugestao(Acao):
    guardar: bool


# ------------------------------------------------------------ rotas


def criar_rotas_da_jornada(
    servico: ServicoDaJornada,
    canal: CanalDeEventos,
    nome_do_autor: NomeDoAutor,
    opcoes: OpcoesSSE | None = None,
) -> APIRouter:
    opcoes = opcoes or OpcoesSSE()
    rotas = APIRouter(prefix="/api/v1/execucoes", tags=["jornada"])

    def autor(request: Request) -> str:
        usuario = getattr(request.state, "usuario", None)
        return str(usuario.id) if usuario is not None else AUTOR_LOCAL

    def com_nome(dados: dict[str, Any], autor_id: str) -> dict[str, Any]:
        nome = nome_do_autor(autor_id)
        dados["autor_nome"], dados["autor_cargo"] = nome if nome else (None, None)
        return dados

    def evento_json(e: Evento) -> dict[str, Any]:
        dados = {
            "seq": e.seq,
            "tipo": e.tipo.value,
            "camada": e.camada,
            "tentativa": e.tentativa,
            "autor": e.autor,
            "quando": _iso(e.quando),
            "conteudo": e.conteudo,
        }
        return com_nome(dados, e.autor)

    async def agir(execucao_id: UUID, acao: Awaitable[None]) -> Any:
        try:
            await acao
        except ExecucaoNaoEncontrada:
            raise HTTPException(status_code=404, detail="execução não encontrada") from None
        # Mensagens fixas montadas aqui, sem o texto da exceção (mesma regra das páginas de acesso).
        except EventoDesatualizado as erro:
            return JSONResponse(
                {
                    "detail": f"a tela está desatualizada: o último evento é o {erro.ultimo}",
                    "ultimo_evento": erro.ultimo,
                },
                status_code=409,
            )
        except AgenteOcupado as erro:
            return JSONResponse(
                {"detail": f"o agente está trabalhando na camada {erro.camada}", "camada": erro.camada},
                status_code=409,
            )
        except (TransicaoInvalida, ValueError) as erro:
            raise HTTPException(status_code=422, detail=str(erro)) from None
        return {"ultimo_evento": servico.estado(execucao_id).ultimo_seq}

    # ---------------------------------------------------------- execução

    @rotas.post("", status_code=201)
    async def iniciar(corpo: Iniciar, request: Request) -> dict[str, Any]:
        execucao_id = await servico.iniciar(autor=autor(request), velocidade=corpo.velocidade)
        return {"id": str(execucao_id), "ultimo_evento": servico.estado(execucao_id).ultimo_seq}

    @rotas.get("/atual")
    def atual() -> dict[str, Any]:
        execucao_id = servico.mais_recente()
        if execucao_id is None:
            raise HTTPException(status_code=404, detail="nenhuma execução ainda")
        estado = servico.estado(execucao_id)
        return {
            "id": str(execucao_id),
            "fonte": estado.fonte,
            "modo": estado.modo,
            "velocidade": estado.velocidade,
            "ultimo_evento": estado.ultimo_seq,
            "concluida": estado.concluida,
            "camadas": {str(n): e.value for n, e in estado.camadas.items()},
        }

    @rotas.get("/{execucao_id}/fonte")
    def fonte(execucao_id: UUID) -> dict[str, Any]:
        _existir(servico, execucao_id)
        return servico.fonte()

    # ---------------------------------------------------------- camadas

    @rotas.post("/{execucao_id}/camadas/{camada}/aprovar")
    async def aprovar(execucao_id: UUID, camada: int, corpo: Acao, request: Request) -> Any:
        return await agir(
            execucao_id, servico.aprovar(execucao_id, camada, autor=autor(request), visto=corpo.ultimo_evento)
        )

    @rotas.post("/{execucao_id}/camadas/{camada}/ajustar")
    async def ajustar(execucao_id: UUID, camada: int, corpo: Ajuste, request: Request) -> Any:
        return await agir(
            execucao_id,
            servico.ajustar(execucao_id, camada, corpo.pedido, autor=autor(request), visto=corpo.ultimo_evento),
        )

    @rotas.post("/{execucao_id}/camadas/{camada}/gerar-de-novo")
    async def gerar_de_novo(execucao_id: UUID, camada: int, corpo: Acao, request: Request) -> Any:
        return await agir(
            execucao_id, servico.gerar_de_novo(execucao_id, camada, autor=autor(request), visto=corpo.ultimo_evento)
        )

    @rotas.get("/{execucao_id}/camadas/{camada}/versoes/{numero}")
    def versao(execucao_id: UUID, camada: int, numero: int) -> dict[str, Any]:
        try:
            v = servico.versao(execucao_id, camada, numero)
        except (ExecucaoNaoEncontrada, VersaoNaoEncontrada):
            raise HTTPException(status_code=404, detail="versão não encontrada") from None
        return {"camada": v.camada, "numero": v.numero, "hash": v.hash, "conteudo": v.conteudo}

    @rotas.get("/{execucao_id}/camadas/{camada}/diferencas")
    def diferencas(execucao_id: UUID, camada: int, de: int, para: int) -> dict[str, Any]:
        try:
            d = servico.diferencas(execucao_id, camada, de=de, para=para)
        except (ExecucaoNaoEncontrada, VersaoNaoEncontrada):
            raise HTTPException(status_code=404, detail="versão não encontrada") from None
        lista = lambda itens: [{"lista": i.lista, "id": i.id, "nome": i.nome} for i in itens]  # noqa: E731
        return {"entrou": lista(d.entrou), "saiu": lista(d.saiu), "mudou": lista(d.mudou)}

    # ---------------------------------------------------------- regras, sugestões e conversa

    @rotas.post("/{execucao_id}/regras/lote")
    async def lote(execucao_id: UUID, corpo: Acao, request: Request) -> Any:
        return await agir(
            execucao_id, servico.aprovar_regras_em_lote(execucao_id, autor=autor(request), visto=corpo.ultimo_evento)
        )

    @rotas.post("/{execucao_id}/regras/{regra}/decisao")
    async def decidir_regra(execucao_id: UUID, regra: str, corpo: DecisaoDeRegra, request: Request) -> Any:
        return await agir(
            execucao_id,
            servico.decidir_regra(
                execucao_id,
                regra,
                DecisaoRegra(corpo.decisao),
                autor=autor(request),
                visto=corpo.ultimo_evento,
                texto=corpo.texto,
            ),
        )

    @rotas.post("/{execucao_id}/sugestoes/{sugestao}/decisao")
    async def decidir_sugestao(execucao_id: UUID, sugestao: str, corpo: DecisaoDeSugestao, request: Request) -> Any:
        return await agir(
            execucao_id,
            servico.decidir_sugestao(
                execucao_id, sugestao, guardar=corpo.guardar, autor=autor(request), visto=corpo.ultimo_evento
            ),
        )

    @rotas.post("/{execucao_id}/perguntas")
    async def perguntar(execucao_id: UUID, corpo: Texto, request: Request) -> Any:
        return await agir(
            execucao_id, servico.perguntar(execucao_id, corpo.texto, autor=autor(request), visto=corpo.ultimo_evento)
        )

    @rotas.post("/{execucao_id}/especialista")
    async def especialista(execucao_id: UUID, corpo: Texto, request: Request) -> Any:
        return await agir(
            execucao_id,
            servico.perguntar_especialista(execucao_id, corpo.texto, autor=autor(request), visto=corpo.ultimo_evento),
        )

    @rotas.post("/{execucao_id}/convivencia")
    async def convivencia(execucao_id: UUID, corpo: Acao, request: Request) -> Any:
        return await agir(
            execucao_id, servico.gerar_convivencia(execucao_id, autor=autor(request), visto=corpo.ultimo_evento)
        )

    # ---------------------------------------------------------- auditoria

    @rotas.get("/{execucao_id}/auditoria")
    def auditoria(execucao_id: UUID) -> list[dict[str, Any]]:
        _existir(servico, execucao_id)
        return [
            com_nome(
                {
                    "seq": r.seq,
                    "autor": r.autor,
                    "acao": r.acao,
                    "alvo": r.alvo,
                    "quando": _iso(r.quando),
                    "hash_conteudo": r.hash_conteudo,
                    "hash_anterior": r.hash_anterior,
                    "hash": r.hash,
                    "hash_curto": r.curto,
                },
                r.autor,
            )
            for r in servico.auditoria(execucao_id)
        ]

    @rotas.get("/{execucao_id}/auditoria/verificacao")
    def verificacao(execucao_id: UUID) -> dict[str, Any]:
        _existir(servico, execucao_id)
        resultado = servico.verificar_auditoria(execucao_id)
        return {"integra": resultado.integra, "quebra_em": resultado.quebra_em}

    # ---------------------------------------------------------- SSE

    @rotas.get("/{execucao_id}/eventos")
    async def eventos(execucao_id: UUID, request: Request, desde: int = 0) -> StreamingResponse:
        if not await run_in_threadpool(servico.existe, execucao_id):
            raise HTTPException(status_code=404, detail="execução não encontrada")
        cabecalho = request.headers.get("last-event-id", "")
        desde = max(desde, int(cabecalho) if cabecalho.isdigit() else 0)
        fluxo = fluxo_de_eventos(
            execucao_id,
            desde,
            ler=lambda d: servico.eventos(execucao_id, d),
            canal=canal,
            formatar=lambda e: _sse(e.seq, e.tipo.value, evento_json(e)),
            opcoes=opcoes,
        )
        return StreamingResponse(
            fluxo,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return rotas


async def fluxo_de_eventos(
    execucao_id: UUID,
    desde: int,
    *,
    ler: Callable[[int], list[Evento]],
    canal: CanalDeEventos,
    formatar: Callable[[Evento], str],
    opcoes: OpcoesSSE,
) -> AsyncIterator[str]:
    """O que falta desde `desde`, em ordem, e depois os eventos novos, sem repetir nem pular.

    Assina o canal antes de ler o banco: um evento gravado entre as duas coisas
    chega pelos dois caminhos e é descartado na segunda vez, pelo número.
    """
    fila = canal.assinar(execucao_id)
    try:
        ultimo = desde
        for evento in await asyncio.to_thread(ler, ultimo):
            yield formatar(evento)
            ultimo = evento.seq
        pings = 0
        while True:
            try:
                evento = await asyncio.wait_for(fila.get(), opcoes.ping_s)
            except asyncio.TimeoutError:
                yield ": ping\n\n"
                pings += 1
                if opcoes.max_pings is not None and pings >= opcoes.max_pings:
                    return
                continue
            if evento.seq <= ultimo:
                continue
            if evento.seq > ultimo + 1:
                # Faltou algum no meio: relê do banco para manter a ordem.
                for perdido in await asyncio.to_thread(ler, ultimo):
                    yield formatar(perdido)
                    ultimo = perdido.seq
                continue
            yield formatar(evento)
            ultimo = evento.seq
    finally:
        canal.cancelar(execucao_id, fila)


def _sse(seq: int, tipo: str, dados: dict[str, Any]) -> str:
    return f"id: {seq}\nevent: {tipo}\ndata: {json.dumps(dados, ensure_ascii=False)}\n\n"


def _iso(quando: datetime) -> str:
    return quando.isoformat()


def _existir(servico: ServicoDaJornada, execucao_id: UUID) -> None:
    if not servico.existe(execucao_id):
        raise HTTPException(status_code=404, detail="execução não encontrada")
