"""Modo demonstração: o roteiro do croqui servido como se fosse o motor."""

from legacyaas.adapters.outbound.jornada.demo.provedor import ProvedorDemonstracao
from legacyaas.adapters.outbound.jornada.demo.roteiro import (
    PASTA_DO_ROTEIRO,
    Roteiro,
    RoteiroInvalido,
    carregar_roteiro,
    ler_arquivos,
    texto_plano,
    validar_roteiro,
)

__all__ = [
    "PASTA_DO_ROTEIRO",
    "ProvedorDemonstracao",
    "Roteiro",
    "RoteiroInvalido",
    "carregar_roteiro",
    "ler_arquivos",
    "texto_plano",
    "validar_roteiro",
]
