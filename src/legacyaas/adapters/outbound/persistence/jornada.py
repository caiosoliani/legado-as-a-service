"""Repositório da jornada em SQL (SQLite local, Postgres em produção)."""

from __future__ import annotations

from typing import Any, Sequence
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import Connection, Engine
from sqlalchemy.exc import IntegrityError

from legacyaas.adapters.outbound.persistence import tabelas as t
from legacyaas.domain.jornada import Evento, Jornada, TipoEvento, VersaoCamada
from legacyaas.domain.jornada.auditoria import RegistroAuditoria, proximo_registro
from legacyaas.domain.jornada.portas import ConflitoDeConcorrencia

_CRIAM_VERSAO = (TipoEvento.CAMADA_PRONTA, TipoEvento.CAMADA_AJUSTADA, TipoEvento.CAMADA_GERADA_DE_NOVO)


class RepositorioSqlDaJornada:
    """Só acrescenta. Eventos, versões e auditoria de um lote são gravados juntos ou nada."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    # ------------------------------------------------------------ gravação

    def anexar(self, eventos: Sequence[Evento], *, esperado: int) -> None:
        if not eventos:
            return
        execucao_id = eventos[0].execucao_id
        if [e.seq for e in eventos] != list(range(esperado + 1, esperado + 1 + len(eventos))):
            raise ValueError("os eventos precisam continuar a sequência a partir do esperado")
        if any(e.execucao_id != execucao_id for e in eventos):
            raise ValueError("um lote só pode ter eventos de uma execução")
        try:
            with self._engine.begin() as conexao:
                self._gravar(conexao, execucao_id, eventos, esperado)
        except IntegrityError:
            # Duas gravações ao mesmo tempo: a chave (execução, seq) barrou a segunda.
            raise ConflitoDeConcorrencia("outra gravação chegou antes") from None

    def _gravar(self, conexao: Connection, execucao_id: UUID, eventos: Sequence[Evento], esperado: int) -> None:
        existe = conexao.execute(sa.select(t.execucoes.c.id).where(t.execucoes.c.id == execucao_id)).first()
        if esperado == 0:
            if existe:
                raise ConflitoDeConcorrencia("a execução já existe")
            self._criar_execucao(conexao, eventos[0])
        elif not existe:
            raise ValueError("a execução não existe")

        ultimo = conexao.execute(
            sa.select(sa.func.coalesce(sa.func.max(t.eventos.c.seq), 0)).where(t.eventos.c.execucao_id == execucao_id)
        ).scalar_one()
        if ultimo != esperado:
            raise ConflitoDeConcorrencia(f"esperava o evento {esperado}, o último gravado é {ultimo}")

        conexao.execute(t.eventos.insert(), [_linha_evento(e) for e in eventos])

        anterior = self._ultimo_registro(conexao, execucao_id)
        for evento in eventos:
            if evento.tipo in _CRIAM_VERSAO and evento.conteudo.get("nova", True):
                c = evento.conteudo
                conexao.execute(
                    t.versoes_camada.insert().values(
                        execucao_id=execucao_id,
                        camada=evento.camada,
                        numero=c["versao"],
                        conteudo=c["conteudo"],
                        hash=c["hash"],
                        criada_em=evento.quando,
                    )
                )
            registro = proximo_registro(anterior, evento)
            if registro:
                conexao.execute(t.auditoria.insert().values(**registro.__dict__))
                anterior = registro
            if evento.tipo is TipoEvento.EXECUCAO_CONCLUIDA:
                conexao.execute(
                    t.execucoes.update().where(t.execucoes.c.id == execucao_id).values(concluida_em=evento.quando)
                )

    @staticmethod
    def _criar_execucao(conexao: Connection, inicio: Evento) -> None:
        if inicio.tipo is not TipoEvento.EXECUCAO_INICIADA:
            raise ValueError("uma execução nova começa por execucao_iniciada")
        conexao.execute(
            t.execucoes.insert().values(
                id=inicio.execucao_id,
                fonte=inicio.conteudo["fonte"],
                modo=inicio.conteudo["modo"],
                velocidade=float(inicio.conteudo.get("velocidade", 1)),
                autor=inicio.autor,
                criada_em=inicio.quando,
            )
        )

    @staticmethod
    def _ultimo_registro(conexao: Connection, execucao_id: UUID) -> RegistroAuditoria | None:
        linha = conexao.execute(
            sa.select(t.auditoria)
            .where(t.auditoria.c.execucao_id == execucao_id)
            .order_by(t.auditoria.c.seq.desc())
            .limit(1)
        ).mappings().first()
        return RegistroAuditoria(**linha) if linha else None

    # ------------------------------------------------------------ leitura

    def carregar(self, execucao_id: UUID) -> Jornada | None:
        eventos = self.eventos(execucao_id)
        return Jornada.reconstruir(eventos) if eventos else None

    def eventos(self, execucao_id: UUID, desde: int = 0) -> list[Evento]:
        with self._engine.connect() as conexao:
            linhas = conexao.execute(
                sa.select(t.eventos)
                .where(t.eventos.c.execucao_id == execucao_id, t.eventos.c.seq > desde)
                .order_by(t.eventos.c.seq)
            ).mappings()
            return [_evento(linha) for linha in linhas]

    def versao(self, execucao_id: UUID, camada: int, numero: int) -> VersaoCamada | None:
        with self._engine.connect() as conexao:
            linha = conexao.execute(
                sa.select(t.versoes_camada).where(
                    t.versoes_camada.c.execucao_id == execucao_id,
                    t.versoes_camada.c.camada == camada,
                    t.versoes_camada.c.numero == numero,
                )
            ).mappings().first()
        if linha is None:
            return None
        return VersaoCamada(camada=camada, numero=numero, conteudo=linha["conteudo"], hash=linha["hash"])

    def auditoria(self, execucao_id: UUID) -> list[RegistroAuditoria]:
        with self._engine.connect() as conexao:
            linhas = conexao.execute(
                sa.select(t.auditoria).where(t.auditoria.c.execucao_id == execucao_id).order_by(t.auditoria.c.seq)
            ).mappings()
            return [RegistroAuditoria(**linha) for linha in linhas]

    def mais_recente(self) -> UUID | None:
        with self._engine.connect() as conexao:
            return conexao.execute(
                sa.select(t.execucoes.c.id).order_by(t.execucoes.c.criada_em.desc()).limit(1)
            ).scalar_one_or_none()

    def em_andamento(self) -> list[UUID]:
        with self._engine.connect() as conexao:
            return list(
                conexao.execute(
                    sa.select(t.execucoes.c.id)
                    .where(t.execucoes.c.concluida_em.is_(None))
                    .order_by(t.execucoes.c.criada_em)
                ).scalars()
            )


def _linha_evento(e: Evento) -> dict[str, Any]:
    return {
        "execucao_id": e.execucao_id,
        "seq": e.seq,
        "tipo": e.tipo.value,
        "camada": e.camada,
        "tentativa": e.tentativa,
        "autor": e.autor,
        "conteudo": dict(e.conteudo),
        "quando": e.quando,
    }


def _evento(linha: Any) -> Evento:
    return Evento(
        execucao_id=linha["execucao_id"],
        seq=linha["seq"],
        tipo=TipoEvento(linha["tipo"]),
        autor=linha["autor"],
        quando=linha["quando"],
        conteudo=linha["conteudo"],
        camada=linha["camada"],
        tentativa=linha["tentativa"],
    )
