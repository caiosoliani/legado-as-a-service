"""T1 e T2 da Fase 0: configuração por variáveis de ambiente."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from legacyaas.config.settings import ConfigurationError, Settings

PROD = {
    "AMBIENTE": "prod",
    "DATABASE_URL": "postgresql://usuario:segredo-do-banco@servidor/base",
    "ACESSO_USUARIO": "grupo",
    "ACESSO_SENHA": "segredo-de-acesso",
}


def test_local_defaults_use_sqlite_without_password() -> None:
    settings = Settings.from_env({})
    assert settings.database_url.startswith("sqlite:///")
    assert settings.credentials is None
    assert settings.version == "local"


def test_prod_reads_all_variables() -> None:
    settings = Settings.from_env({**PROD, "RENDER_GIT_COMMIT": "abc123"})
    assert settings.database_url == PROD["DATABASE_URL"]
    assert settings.credentials == ("grupo", "segredo-de-acesso")
    assert settings.version == "abc123"
    assert settings.producao  # cookie de sessão só por HTTPS


def test_local_nao_e_producao() -> None:
    assert not Settings.from_env({}).producao


@pytest.mark.parametrize("value", [None, "", "  "])
@pytest.mark.parametrize("name", ["DATABASE_URL", "ACESSO_USUARIO", "ACESSO_SENHA"])
def test_prod_requires_each_variable_without_leaking_values(name: str, value: str | None) -> None:
    env = {k: v for k, v in PROD.items() if k != name}
    if value is not None:
        env[name] = value
    with pytest.raises(ConfigurationError) as error:
        Settings.from_env(env)
    assert name in str(error.value)
    assert "segredo" not in str(error.value)


def test_unknown_environment_is_rejected() -> None:
    # Um erro de digitação ("production") não pode publicar o app sem senha.
    with pytest.raises(ConfigurationError, match="AMBIENTE"):
        Settings.from_env({**PROD, "AMBIENTE": "production"})


@pytest.mark.parametrize("name", ["ACESSO_USUARIO", "ACESSO_SENHA"])
def test_half_configured_credentials_are_rejected_locally(name: str) -> None:
    with pytest.raises(ConfigurationError):
        Settings.from_env({name: "valor"})


def test_user_with_colon_is_rejected() -> None:
    # HTTP Basic separa usuário e senha no primeiro ":"; esse login nunca funcionaria.
    with pytest.raises(ConfigurationError, match="ACESSO_USUARIO"):
        Settings.from_env({**PROD, "ACESSO_USUARIO": "a:b"})


def test_repr_hides_secrets() -> None:
    assert "segredo" not in repr(Settings.from_env(PROD))


def test_app_does_not_start_in_prod_without_password() -> None:
    env = {k: v for k, v in os.environ.items() if k not in PROD}
    env |= {"AMBIENTE": "prod", "DATABASE_URL": PROD["DATABASE_URL"], "PYTHONPATH": "src", "PYTHONUTF8": "1"}
    result = subprocess.run(
        [sys.executable, "-c", "import legacyaas.adapters.inbound.api.app"],
        env=env, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert result.returncode != 0
    assert "ACESSO_SENHA" in result.stderr
    assert "segredo" not in result.stderr
