"""Configuração lida das variáveis de ambiente (spec da Fase 0, seção 4)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

_REQUIRED_IN_PROD = ("DATABASE_URL", "ACESSO_USUARIO", "ACESSO_SENHA")


class ConfigurationError(RuntimeError):
    """Configuração inválida. A mensagem cita nomes de variáveis, nunca valores."""


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default="sqlite:///scionforge.db", repr=False)
    credentials: tuple[str, str] | None = field(default=None, repr=False)
    version: str = "local"
    producao: bool = False

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Settings:
        values = {name: value for name, value in env.items() if value.strip()}

        environment = values.get("AMBIENTE", "local")
        if environment not in ("local", "prod"):
            raise ConfigurationError("AMBIENTE deve ser 'local' ou 'prod'")
        if environment == "prod":
            missing = [name for name in _REQUIRED_IN_PROD if name not in values]
            if missing:
                raise ConfigurationError(f"Variáveis obrigatórias ausentes: {', '.join(missing)}")

        user, password = values.get("ACESSO_USUARIO"), values.get("ACESSO_SENHA")
        if (user is None) != (password is None):
            raise ConfigurationError("Defina ACESSO_USUARIO e ACESSO_SENHA juntas")
        if user and ":" in user:
            raise ConfigurationError("ACESSO_USUARIO não pode conter ':'")

        return cls(
            database_url=values.get("DATABASE_URL", cls.database_url),
            credentials=(user, password) if user and password else None,
            version=values.get("RENDER_GIT_COMMIT", cls.version),
            producao=environment == "prod",
        )
