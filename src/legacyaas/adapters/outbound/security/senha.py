"""Senhas guardadas com scrypt, da biblioteca padrão do Python.

Formato: scrypt$n$r$p$sal$hash, para os parâmetros poderem subir no futuro sem
invalidar as senhas antigas.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

_N, _R, _P = 2**14, 8, 1  # cerca de 16 MB e algumas dezenas de ms por senha


class CifradorScrypt:
    def gerar(self, senha: str) -> str:
        sal = secrets.token_bytes(16)
        chave = hashlib.scrypt(senha.encode("utf-8"), salt=sal, n=_N, r=_R, p=_P)
        return f"scrypt${_N}${_R}${_P}${sal.hex()}${chave.hex()}"

    def conferir(self, senha: str, guardado: str) -> bool:
        try:
            nome, n, r, p, sal, chave = guardado.split("$")
            if nome != "scrypt":
                return False
            calculada = hashlib.scrypt(
                senha.encode("utf-8"), salt=bytes.fromhex(sal), n=int(n), r=int(r), p=int(p)
            )
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(calculada, bytes.fromhex(chave))
