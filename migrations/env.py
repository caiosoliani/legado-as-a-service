"""Executa as migrações no banco definido em DATABASE_URL (SQLite local, se ausente).

Regra: migrações só acrescentam, para a versão anterior do app continuar funcionando.
"""

import os

from alembic import context

from legacyaas.adapters.outbound.persistence.database import create_database
from legacyaas.config.settings import Settings

if context.is_offline_mode():
    raise SystemExit("O modo --sql não é suportado")

engine = create_database(Settings.from_env(os.environ).database_url)
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
