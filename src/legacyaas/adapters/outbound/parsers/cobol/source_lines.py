"""Leitura de linhas COBOL: área de código e instruções lógicas.

Em sistemas reais, uma instrução costuma ocupar várias linhas (a fórmula de um
COMPUTE, a condição de um IF). Este módulo junta essas linhas numa instrução só,
guardando a primeira e a última linha para a citação, e descarta comentários.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Palavras que abrem uma instrução nova (ou fecham a anterior).
_STARTERS = frozenset(
    """
    ACCEPT ADD ALTER CALL CANCEL CLOSE COMPUTE CONTINUE DELETE DISPLAY DIVIDE
    ELSE EVALUATE EXEC EXIT GENERATE GO GOBACK IF INITIALIZE INITIATE INSPECT
    INVALID MERGE MOVE MULTIPLY OPEN PERFORM READ RELEASE RETURN REWRITE SEARCH
    SET SORT START STOP STRING SUBTRACT TERMINATE UNSTRING WHEN WRITE AT
    """.split()
)
# "NOT" só abre instrução nova nestas formas; em "NOT = SPACES" é parte da condição.
_NOT_STARTERS = frozenset({"INVALID", "AT", "ON"})
_PARAGRAPH = re.compile(r"^(?=[A-Z0-9-]*[A-Z])[A-Z0-9][A-Z0-9-]*\.\s*$", re.IGNORECASE)


@dataclass(frozen=True)
class Statement:
    text: str
    start_line: int
    end_line: int


def code_area(raw: str) -> str | None:
    """Devolve o código da linha, ou None se for comentário ou estiver vazia."""
    line = raw.rstrip("\n")
    if len(line) >= 7 and (line[:6].isdigit() or line[:6].isspace()):
        if line[6] in "*/":
            return None
        line = line[7:]
    code = line.strip()
    if not code or code.startswith("*"):
        return None
    return code


def _opens_statement(code: str) -> bool:
    words = code.upper().split()
    first = words[0]
    if first in _STARTERS or first.startswith("END-"):
        return True
    if first == "NOT" and len(words) > 1 and words[1] in _NOT_STARTERS:
        return True
    return bool(_PARAGRAPH.match(code))


def statements(content: str) -> list[Statement]:
    """Agrupa as linhas de código em instruções lógicas, com a faixa de linhas."""
    result: list[Statement] = []
    parts: list[str] = []
    start = end = 0
    closed = True

    def flush() -> None:
        if parts:
            result.append(Statement(" ".join(parts), start, end))
            parts.clear()

    for lineno, raw in enumerate(content.splitlines(), start=1):
        code = code_area(raw)
        if code is None:
            continue
        if closed or _opens_statement(code):
            flush()
            start = lineno
        parts.append(code)
        end = lineno
        closed = code.endswith(".")
    flush()
    return result
