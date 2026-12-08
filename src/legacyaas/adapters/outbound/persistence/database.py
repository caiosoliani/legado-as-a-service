"""Conexão com o banco: SQLite local ou Postgres (Neon)."""

from __future__ import annotations

import logging

from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.exc import SQLAlchemyError

_log = logging.getLogger(__name__)


def create_database(url: str) -> Engine:
    """Prepara a conexão sem abri-la. Os erros nunca mostram a URL, que contém a senha."""
    try:
        parsed = make_url(url)
        if parsed.drivername in ("postgres", "postgresql"):
            parsed = parsed.set(drivername="postgresql+psycopg")
        if parsed.get_backend_name() != "postgresql":
            return create_engine(parsed)
        # O Neon pausa sem uso: pool_pre_ping descarta conexões que ele encerrou.
        return create_engine(
            parsed, pool_pre_ping=True, pool_size=3, max_overflow=2, connect_args={"connect_timeout": 10}
        )
    except (SQLAlchemyError, ValueError):
        raise ValueError("DATABASE_URL inválida") from None


def is_available(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        _log.warning("Banco indisponível: %s", type(exc).__name__)
        return False
