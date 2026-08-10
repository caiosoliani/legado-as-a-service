"""Testes de segurança do redator (RNF3): nada sensível pode vazar ao LLM."""

from legacyaas.adapters.outbound.security.regex_redactor import RegexSecretRedactor
from legacyaas.domain.ports import SecretRedactor


def _redactor() -> RegexSecretRedactor:
    return RegexSecretRedactor()


def test_satisfies_port() -> None:
    assert isinstance(_redactor(), SecretRedactor)


def test_redacts_email() -> None:
    out = _redactor().redact("Notificar joao.silva@banco.com.br em erro")
    assert "joao.silva@banco.com.br" not in out
    assert "[REDACTED_EMAIL]" in out


def test_redacts_cpf() -> None:
    out = _redactor().redact("MOVE '123.456.789-00' TO WS-CPF")
    assert "123.456.789-00" not in out
    assert "[REDACTED_CPF]" in out


def test_redacts_card_number() -> None:
    out = _redactor().redact("Cartao 4111111111111111 aprovado")
    assert "4111111111111111" not in out
    assert "[REDACTED_CARD]" in out


def test_redacts_secret_assignment_cobol_style() -> None:
    out = _redactor().redact("05 DB-PASSWORD VALUE 'S3nh4Secreta'.")
    assert "S3nh4Secreta" not in out
    assert "[REDACTED_SECRET]" in out


def test_redacts_api_key_kv() -> None:
    out = _redactor().redact("api_key=sk_live_abc123XYZ")
    assert "sk_live_abc123XYZ" not in out
    assert "[REDACTED_SECRET]" in out


def test_preserves_ordinary_business_logic() -> None:
    src = "IF WS-SALDO < 0 THEN MOVE 'SALDO NEGATIVO' TO WS-MSG"
    assert _redactor().redact(src) == src
