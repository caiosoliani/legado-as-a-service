"""T13 da spec da Fase 1: o núcleo da jornada não conhece o exemplo da demonstração.

O teste de dependências já barra frameworks e banco no domínio e na aplicação.
Este vai além: nenhum nome do sistema de exemplo, nem de tecnologia legada,
pode aparecer no código da jornada, nem mesmo em comentário.
"""

from __future__ import annotations

import pathlib

import pytest

SRC = pathlib.Path(__file__).resolve().parents[2] / "src" / "legacyaas"
PASTAS = [SRC / "domain" / "jornada", SRC / "application" / "jornada"]

PROIBIDOS = (
    "sigecc",
    "cordilheira",
    "cobol",
    "cics",
    "jcl",
    "db2",
    "copybook",
    "bms",
    "tb_",
    "cpmf",
    "tarifa",
)


def _arquivos() -> list[pathlib.Path]:
    return sorted(p for pasta in PASTAS if pasta.exists() for p in pasta.rglob("*.py"))


def test_dominio_da_jornada_existe() -> None:
    assert (SRC / "domain" / "jornada").is_dir()


@pytest.mark.parametrize("arquivo", _arquivos(), ids=lambda p: p.relative_to(SRC).as_posix())
def test_sem_nomes_do_exemplo(arquivo: pathlib.Path) -> None:
    texto = arquivo.read_text(encoding="utf-8").lower()
    achados = [nome for nome in PROIBIDOS if nome in texto]
    assert not achados, f"{arquivo.name} cita {achados}: isso pertence ao adaptador de demonstração"
