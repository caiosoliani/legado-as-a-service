"""Provedor de demonstração: responde à jornada lendo o roteiro do croqui.

Não analisa código nem chama modelo de IA: tudo vem dos arquivos de
`roteiro/`. Em ajustes, só o principal de cada camada está roteirizado; os
outros recebem a resposta honesta de que chegam com o motor (decisão 1B da
spec da Fase 1).
"""

from __future__ import annotations

import copy
import re
from typing import Any, Mapping

from legacyaas.adapters.outbound.jornada.demo.roteiro import (
    Ferramenta,
    PassoDisse,
    PassoFerramenta,
    PassoIncertezas,
    PassoPensou,
    PassoSugestao,
    Ref,
    Roteiro,
    carregar_roteiro,
)
from legacyaas.application.jornada.provedor import Passo, Resultado
from legacyaas.domain.jornada.eventos import TipoEvento
from legacyaas.domain.jornada.jornada import EstadoJornada

PAUSA_BASE_DO_PENSAMENTO_MS = 700
PAUSA_POR_SEGUNDO_PENSADO_MS = 90
"""Mesmo ritmo do croqui: o bloco "Pensando…" dura 700 ms + 90 ms por segundo anunciado."""


class ProvedorDemonstracao:
    modo = "demonstracao"

    def __init__(self, roteiro: Roteiro | None = None) -> None:
        self._r = roteiro or carregar_roteiro()

    # ------------------------------------------------------------ fonte e camadas

    def fonte(self) -> Mapping[str, Any]:
        return self._r.fonte.model_dump(exclude_none=True)

    def rodar_camada(self, estado: EstadoJornada, camada: int) -> Resultado:
        valores = {"sugestoes_nao_descartadas": _nao_descartadas(estado)}
        passos: list[Passo] = []
        for p in self._r.narrativa.camadas[camada]:
            if isinstance(p, PassoDisse):
                passos.append(Passo(TipoEvento.AGENTE_DISSE, _fala(p.texto, p.refs, p.destaque), p.pausa_ms))
            elif isinstance(p, PassoPensou):
                texto = next((a.texto for a in p.alternativas if _vale(a.se, estado)), p.texto)
                pausa = PAUSA_BASE_DO_PENSAMENTO_MS + p.segundos * PAUSA_POR_SEGUNDO_PENSADO_MS
                passos.append(Passo(TipoEvento.AGENTE_PENSOU, {"texto": texto, "segundos": p.segundos}, pausa))
            elif isinstance(p, PassoFerramenta):
                passos.append(_ferramenta(p, valores))
            elif isinstance(p, PassoSugestao):
                # A sugestão viaja inteira no evento: a tela não conhece o roteiro.
                sugestao = {"id": p.id, **self._r.sugestoes[p.id].model_dump()}
                passos.append(Passo(TipoEvento.SUGESTAO, sugestao, p.pausa_ms))
            elif isinstance(p, PassoIncertezas):
                passos += [Passo(TipoEvento.INCERTEZA, {"texto": t}) for t in self._r.incertezas[camada]]
        return Resultado(tuple(passos), self._conteudo(camada))

    def _conteudo(self, camada: int) -> dict[str, Any]:
        conteudo = copy.deepcopy(self._r.camadas[camada])
        conteudo["gate"] = self._r.gates[camada].model_dump(exclude_none=True)
        return conteudo

    # ------------------------------------------------------------ ajustes

    def ajustar(self, estado: EstadoJornada, camada: int, pedido: str) -> Resultado:
        textos = self._r.textos_de_ajuste
        ajuste = self._r.ajustes.get(camada)
        reconhecido = ajuste is not None and all(
            re.search(expressao, pedido, re.IGNORECASE) for expressao in (ajuste.reconhece.alvo, ajuste.reconhece.acao)
        )
        if not reconhecido:
            gate = self._r.gates[camada]
            if gate.ajuste_principal is None:
                return _so_fala(textos.recusa_sem_ajuste)
            return _so_fala(textos.recusa.replace("{ajuste}", gate.ajustes[gate.ajuste_principal]))

        atual = self._atual(estado, camada)
        novo = _aplicar(atual, ajuste.operacoes)
        if novo == atual:
            return _so_fala(textos.sem_mudanca)
        passos = tuple(_ferramenta(f) for f in ajuste.ferramentas) + (_disse(ajuste.resposta),)
        return Resultado(passos, novo)

    def gerar_de_novo(self, estado: EstadoJornada, camada: int) -> Resultado:
        """O roteiro é determinístico: gerar de novo devolve a mesma estrutura."""
        g = self._r.textos_de_ajuste.gerar_de_novo
        passos = (_ferramenta(g.ferramenta, {"camada": camada}), _disse(g.resposta))
        return Resultado(passos, self._atual(estado, camada))

    def _atual(self, estado: EstadoJornada, camada: int) -> dict[str, Any]:
        versao = estado.versao_atual(camada)
        return copy.deepcopy(dict(versao.conteudo)) if versao else self._conteudo(camada)

    # ------------------------------------------------------------ conversa e reações

    def responder(self, estado: EstadoJornada, pergunta: str) -> Resultado:
        c = self._r.conversa
        busca = _ferramenta(c.busca)
        for resposta in c.respostas:
            if re.search(resposta.padrao, pergunta, re.IGNORECASE):
                return Resultado((busca, Passo(TipoEvento.AGENTE_DISSE, _fala(resposta.texto, resposta.refs))))
        return Resultado((busca, _disse(c.sem_evidencia), Passo(TipoEvento.INCERTEZA, {"texto": pergunta})))

    def reagir_a_correcao(self, estado: EstadoJornada, regra: str) -> Resultado:
        reacao = self._r.narrativa.reacoes.correcao
        especifica = reacao.por_regra.get(regra)
        ferramenta = reacao.ferramenta
        if especifica:
            ferramenta = ferramenta.model_copy(update={"resultado": especifica.resultado})
        resposta = (especifica.resposta if especifica else reacao.resposta).replace("{regra}", regra)
        return Resultado((_ferramenta(ferramenta, {"regra": regra}), _disse(resposta)))

    def gerar_convivencia(self, estado: EstadoJornada) -> Resultado:
        configuracao = copy.deepcopy(self._r.camadas[5]["convivencia"])
        return Resultado(
            (Passo(TipoEvento.CONVIVENCIA_GERADA, configuracao), _disse(self._r.narrativa.reacoes.convivencia))
        )

    def concluir(self, estado: EstadoJornada) -> Resultado:
        return _so_fala(self._r.narrativa.reacoes.conclusao)


# ------------------------------------------------------------ apoio


def _nao_descartadas(estado: EstadoJornada) -> int:
    return sum(1 for decisao in estado.sugestoes.values() if decisao != "descartada")


def _vale(condicao: Any, estado: EstadoJornada) -> bool:
    return estado.versao_aprovada.get(condicao.camada) == condicao.versao_aprovada


def _preencher(texto: str, valores: Mapping[str, Any]) -> str:
    for chave, valor in valores.items():
        texto = texto.replace("{" + chave + "}", str(valor))
    return texto


def _fala(texto: str, refs: Mapping[str, Ref] | None = None, destaque: Any = None) -> dict[str, Any]:
    conteudo: dict[str, Any] = {
        "texto": texto,
        "refs": {k: r.model_dump(exclude_none=True) for k, r in (refs or {}).items()},
    }
    if destaque is not None:
        conteudo["destaque"] = destaque.model_dump()
    return conteudo


def _disse(texto: str) -> Passo:
    return Passo(TipoEvento.AGENTE_DISSE, _fala(texto))


def _so_fala(texto: str) -> Resultado:
    return Resultado((_disse(texto),))


def _ferramenta(f: Ferramenta, valores: Mapping[str, Any] | None = None) -> Passo:
    valores = valores or {}
    conteudo: dict[str, Any] = {"nome": f.nome, "argumento": _preencher(f.argumento, valores)}
    if f.resultado is not None:
        conteudo["resultado"] = _preencher(f.resultado, valores)
    if f.contagem is not None:
        conteudo["contagem"] = f.contagem.model_dump()
    return Passo(TipoEvento.FERRAMENTA, conteudo, f.pausa_ms)


def _aplicar(conteudo: Mapping[str, Any], operacoes: list[Any]) -> dict[str, Any]:
    """Aplica as operações do ajuste. Repetir o mesmo ajuste dá o mesmo resultado."""
    novo = copy.deepcopy(dict(conteudo))
    for op in operacoes:
        lista = novo[op.lista]
        if op.op == "remover":
            novo[op.lista] = [x for x in lista if x["id"] != op.id]
        elif op.op == "incluir":
            novo[op.lista] = [x for x in lista if x["id"] != op.item["id"]] + [copy.deepcopy(op.item)]
        else:
            for x in lista:
                if x["id"] == op.id:
                    x.update(copy.deepcopy(op.campos))
    return novo
