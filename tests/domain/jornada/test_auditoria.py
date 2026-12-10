"""T4 da spec da Fase 1: auditoria com hash encadeado."""

from __future__ import annotations

import dataclasses
import hashlib

import pytest

from legacyaas.domain.jornada import DecisaoRegra, TipoEvento
from legacyaas.domain.jornada.auditoria import (
    HASH_INICIAL,
    RegistroAuditoria,
    auditar,
    proximo_registro,
    verificar_cadeia,
)
from legacyaas.domain.jornada.canonico import hash_de
from tests.domain.jornada.apoio import ANA, BETO, CAMADA_1_V2, instante, jornada_ate


def _cadeia() -> list[RegistroAuditoria]:
    jornada = jornada_ate(1)
    jornada.decidir_sugestao("S0", guardar=True, autor=BETO, agora=instante(12))
    jornada.ajustar_camada(1, pedido="Separe impostos", conteudo=CAMADA_1_V2, autor=ANA, agora=instante(13))
    jornada.aprovar_camada(1, autor=ANA, agora=instante(14))
    return auditar(jornada.eventos)


def test_so_acoes_de_pessoas_que_decidem_viram_auditoria() -> None:
    acoes = [(r.acao, r.alvo, r.autor) for r in _cadeia()]
    assert acoes == [
        (TipoEvento.CAMADA_APROVADA.value, "camada 0", ANA),
        (TipoEvento.SUGESTAO_DECIDIDA.value, "S0", BETO),
        (TipoEvento.CAMADA_AJUSTADA.value, "camada 1", ANA),
        (TipoEvento.CAMADA_APROVADA.value, "camada 1", ANA),
    ]


def test_regras_e_lote_tambem_sao_auditados() -> None:
    jornada = jornada_ate(4)
    jornada.aprovar_regras_em_lote(autor=ANA, agora=instante(41))
    jornada.decidir_regra("R-5", DecisaoRegra.CORRIGIR, texto="Base de 30 dias", autor=ANA, agora=instante(42))
    alvos = [r.alvo for r in auditar(jornada.eventos)][-2:]
    assert alvos == ["R-1, R-7", "R-5"]


def test_cadeia_integra() -> None:
    cadeia = _cadeia()
    assert [r.seq for r in cadeia] == [1, 2, 3, 4]
    assert cadeia[0].hash_anterior == HASH_INICIAL == "0" * 64
    assert all(b.hash_anterior == a.hash for a, b in zip(cadeia, cadeia[1:]))
    assert verificar_cadeia(cadeia).integra
    assert verificar_cadeia(cadeia).quebra_em is None


def test_hash_do_conteudo_aprovado_e_o_da_versao() -> None:
    jornada = jornada_ate(1)
    jornada.ajustar_camada(1, pedido="Separe impostos", conteudo=CAMADA_1_V2, autor=ANA, agora=instante(13))
    jornada.aprovar_camada(1, autor=ANA, agora=instante(14))
    assert auditar(jornada.eventos)[-1].hash_conteudo == hash_de(CAMADA_1_V2)


def test_hash_e_sha256_do_anterior_mais_o_registro_canonico() -> None:
    r = _cadeia()[0]
    corpo = {
        "execucao": str(r.execucao_id),
        "seq": r.seq,
        "autor": r.autor,
        "acao": r.acao,
        "alvo": r.alvo,
        "hash_conteudo": r.hash_conteudo,
        "quando": r.quando.isoformat(),
    }
    import json

    canonico = json.dumps(corpo, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert r.hash == hashlib.sha256((r.hash_anterior + canonico).encode("utf-8")).hexdigest()
    assert r.curto == r.hash[:6]


def test_proximo_registro_continua_a_cadeia_persistida() -> None:
    jornada = jornada_ate(1)
    cadeia = auditar(jornada.eventos)
    novo_evento = jornada.aprovar_camada(1, autor=ANA, agora=instante(14))[0]
    novo = proximo_registro(cadeia[-1], novo_evento)
    assert novo == auditar(jornada.eventos)[-1]
    assert proximo_registro(cadeia[-1], jornada.eventos[0]) is None  # evento não auditável


def test_auditar_nao_depende_de_quando_e_chamado() -> None:
    assert _cadeia() == _cadeia()


@pytest.mark.parametrize("campo,valor", [("alvo", "camada 9"), ("autor", "intruso"), ("hash_conteudo", "f" * 64)])
def test_alterar_um_registro_e_detectado_nele(campo: str, valor: str) -> None:
    cadeia = _cadeia()
    cadeia[2] = dataclasses.replace(cadeia[2], **{campo: valor})
    resultado = verificar_cadeia(cadeia)
    assert not resultado.integra
    assert resultado.quebra_em == 3


def test_alterar_e_recalcular_o_hash_quebra_o_seguinte() -> None:
    cadeia = _cadeia()
    falso = dataclasses.replace(cadeia[1], autor="intruso")
    cadeia[1] = dataclasses.replace(falso, hash=falso.calcular_hash())
    assert verificar_cadeia(cadeia).quebra_em == 3


def test_apagar_um_registro_e_detectado_no_lugar_dele() -> None:
    cadeia = _cadeia()
    del cadeia[1]
    assert verificar_cadeia(cadeia).quebra_em == 2


def test_trocar_a_ordem_e_detectado() -> None:
    cadeia = _cadeia()
    cadeia[1], cadeia[2] = cadeia[2], cadeia[1]
    assert verificar_cadeia(cadeia).quebra_em == 2


def test_apagar_o_ultimo_nao_e_detectavel_sem_referencia_externa() -> None:
    # Limite conhecido de qualquer cadeia de hash: o fim pode ser cortado.
    # O repositório só aceita inclusão (spec, seção 4.3) e a tela mostra o total de registros.
    cadeia = _cadeia()[:-1]
    assert verificar_cadeia(cadeia).integra


def test_cadeia_vazia_e_integra() -> None:
    assert verificar_cadeia([]).integra
