"""JSON canônico e hash: a mesma estrutura sempre gera os mesmos bytes."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def json_canonico(valor: Any) -> str:
    """Chaves ordenadas, sem espaços e com acentos preservados."""
    return json.dumps(valor, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def hash_de(valor: Any) -> str:
    return sha256(json_canonico(valor))
