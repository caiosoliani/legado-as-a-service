"""Portas da jornada: o que o núcleo espera de quem guarda os eventos."""

from __future__ import annotations

from typing import Protocol, Sequence, runtime_checkable
from uuid import UUID

from legacyaas.domain.jornada.auditoria import RegistroAuditoria
from legacyaas.domain.jornada.eventos import Evento
from legacyaas.domain.jornada.jornada import Jornada, VersaoCamada


class ConflitoDeConcorrencia(RuntimeError):
    """Outra aba ou pessoa gravou antes: o último evento não é o que se esperava."""


@runtime_checkable
class RepositorioDaJornada(Protocol):
    """Guarda eventos, versões e auditoria de uma execução, sempre só acrescentando.

    `anexar` grava os eventos novos, as versões que eles criam e os registros de
    auditoria que eles geram, tudo junto ou nada. `esperado` é o número do último
    evento que quem chamou conhecia; se outro gravou antes, nada é gravado.
    """

    def anexar(self, eventos: Sequence[Evento], *, esperado: int) -> None: ...

    def carregar(self, execucao_id: UUID) -> Jornada | None: ...

    def eventos(self, execucao_id: UUID, desde: int = 0) -> list[Evento]: ...

    def versao(self, execucao_id: UUID, camada: int, numero: int) -> VersaoCamada | None: ...

    def auditoria(self, execucao_id: UUID) -> list[RegistroAuditoria]: ...

    def mais_recente(self) -> UUID | None: ...

    def em_andamento(self) -> list[UUID]: ...
