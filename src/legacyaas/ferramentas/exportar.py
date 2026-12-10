"""Exporta as jornadas para um arquivo JSON (backup; spec da Fase 1, seção 7).

Uso, com a URL do banco só no ambiente, nunca em arquivo:

    python -m legacyaas.ferramentas.exportar [arquivo.json]

Exporta execuções, eventos, versões e auditoria, e confere a cadeia de cada
execução. Usuários, convites e sessões ficam de fora: guardam e-mails e hashes
de senha, e não fazem parte da jornada.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import sqlalchemy as sa
from sqlalchemy import Engine

from legacyaas.adapters.outbound.persistence import tabelas as t
from legacyaas.adapters.outbound.persistence.database import create_database
from legacyaas.adapters.outbound.persistence.jornada import RepositorioSqlDaJornada
from legacyaas.config.settings import Settings
from legacyaas.domain.jornada.auditoria import verificar_cadeia


def _json(valor: Any) -> Any:
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {k: _json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_json(v) for v in valor]
    if isinstance(valor, (str, int, float, bool)) or valor is None:
        return valor
    return str(valor)


def exportar(engine: Engine) -> dict[str, Any]:
    repo = RepositorioSqlDaJornada(engine)
    with engine.connect() as conexao:
        execucoes = conexao.execute(sa.select(t.execucoes).order_by(t.execucoes.c.criada_em)).mappings().all()
        versoes = conexao.execute(
            sa.select(t.versoes_camada).order_by(
                t.versoes_camada.c.execucao_id, t.versoes_camada.c.camada, t.versoes_camada.c.numero
            )
        ).mappings().all()

    saida = []
    for execucao in execucoes:
        auditoria = repo.auditoria(execucao["id"])
        saida.append(
            {
                **_json(dict(execucao)),
                "eventos": [_json(e.__dict__) for e in repo.eventos(execucao["id"])],
                "versoes": [_json(dict(v)) for v in versoes if v["execucao_id"] == execucao["id"]],
                "auditoria": [_json(r.__dict__) for r in auditoria],
                "auditoria_integra": verificar_cadeia(auditoria).integra,
            }
        )
    return {"gerado_em": datetime.now(timezone.utc).isoformat(), "execucoes": saida}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    agora = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    destino = Path(args[0] if args else f"exportacao-{agora}.json")

    engine = create_database(Settings.from_env(os.environ).database_url)
    try:
        dados = exportar(engine)
    finally:
        engine.dispose()

    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    total = len(dados["execucoes"])
    quebradas = sum(not e["auditoria_integra"] for e in dados["execucoes"])
    print(f"{total} execução(ões) exportada(s) para {destino}.")
    if quebradas:
        print(f"Atenção: {quebradas} execução(ões) com a cadeia de auditoria quebrada.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
