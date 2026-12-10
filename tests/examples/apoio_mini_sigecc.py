"""Leitores simples e independentes do motor, usados para conferir o gabarito.

Nada aqui importa `legacyaas`: se o gabarito fosse conferido pelo próprio motor,
um erro do motor viraria "resposta certa". Ver planejamento/fase-2-mini-sigecc.md,
seção 9.
"""

from __future__ import annotations

import math
import pathlib
import re
from collections import Counter
from decimal import Decimal

RAIZ = pathlib.Path(__file__).resolve().parents[2]
MINI = RAIZ / "examples" / "mini-sigecc"
SIGECC = MINI / "SIGECC"
CROQUI = RAIZ / "prototipo" / "scionforge-croqui.html"

# --------------------------------------------------------------------------- arquivos

# (pasta de topo, extensão) -> adaptador. O conceito genérico fica no gabarito.
ADAPTADOR = {
    ("cobol", ".cbl"): "cobol-programa",
    ("copy", ".cpy"): "cobol-copybook",
    ("jcl", ".jcl"): "jcl",
    ("jcl", ".prc"): "jcl",
    ("ddl", ".sql"): "db2-ddl",
    ("bms", ".bms"): "cics",
    ("csd", ".csd"): "cics",
}
BINARIOS = {".png"}


def arquivos() -> list[str]:
    """Caminhos relativos a SIGECC/, com barra normal, em ordem."""
    return sorted(p.relative_to(SIGECC).as_posix() for p in SIGECC.rglob("*") if p.is_file())


def adaptador_de(rel: str) -> str | None:
    caminho = pathlib.PurePosixPath(rel)
    return ADAPTADOR.get((caminho.parts[0], caminho.suffix.lower()))


def eh_binario(rel: str) -> bool:
    return pathlib.PurePosixPath(rel).suffix.lower() in BINARIOS


def texto(rel: str) -> str:
    """Conteúdo de um arquivo de texto. Exige ASCII, como diz a spec."""
    return (SIGECC / rel).read_bytes().decode("ascii")


def linhas(rel: str) -> list[str]:
    """Linhas físicas, como o `wc -l` conta (o último fim de linha não abre linha nova)."""
    return texto(rel).splitlines()


def linhas_citadas(cit: dict) -> list[str]:
    """Linhas de uma citação {arquivo, linha} ou {arquivo, de, ate}; vazio se fora do arquivo."""
    todas = linhas(cit["arquivo"])
    de = cit.get("linha", cit.get("de"))
    ate = cit.get("linha", cit.get("ate"))
    if de < 1 or ate > len(todas) or ate < de:
        return []
    return todas[de - 1 : ate]


def nome_de(rel: str) -> str:
    return pathlib.PurePosixPath(rel).stem


def eh_comentario_cobol(linha: str) -> bool:
    return len(linha) > 6 and linha[6] in "*/"


def valor_literal(v: float | int) -> str:
    """18.9 -> '18.9' (casa com '18.90'); 8.2e-05 -> '0.000082'."""
    return format(Decimal(str(v)), "f")


def entropia(s: str) -> float:
    """Entropia de Shannon em bits por caractere."""
    cont = Counter(s)
    return -sum(n / len(s) * math.log2(n / len(s)) for n in cont.values())


# --------------------------------------------------------------------------- dados pessoais

CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")  # mesmo padrão do redator atual
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def cpf_valido(cpf: str) -> bool:
    d = [int(c) for c in cpf if c.isdigit()]
    for pos in (9, 10):
        soma = sum(d[i] * (pos + 1 - i) for i in range(pos))
        if (soma * 10 % 11) % 10 != d[pos]:
            return False
    return True


# --------------------------------------------------------------------------- COBOL

_COPY = re.compile(r"^\s+COPY\s+([A-Z0-9-]+)")
_CALL_ESTATICO = re.compile(r"\bCALL\s+'([A-Z0-9-]+)'")
_LINK = re.compile(r"\bPROGRAM\s*\(\s*'([A-Z0-9-]+)'\s*\)")
_CALL_DINAMICO = re.compile(r"\bCALL\s+([A-Z][A-Z0-9-]*)\b")
_MAPSET = re.compile(r"\bMAPSET\s*\(\s*'([A-Z0-9-]+)'\s*\)")


def ligacoes_do_programa(rel: str) -> set[tuple]:
    """(de, para, tipo, modo) lidas do fonte, ignorando comentários.

    Chamada dinâmica vira (de, None, 'chamada', 'dinamica', linha).
    """
    de = nome_de(rel)
    achadas: set[tuple] = set()
    for n, linha in enumerate(linhas(rel), start=1):
        if eh_comentario_cobol(linha):
            continue
        codigo = linha[7:72]
        if m := _COPY.match(" " + codigo):
            achadas.add((de, m.group(1), "inclui", None))
        for m in _CALL_ESTATICO.finditer(codigo):
            achadas.add((de, m.group(1), "chamada", "estatica"))
        for m in _LINK.finditer(codigo):
            achadas.add((de, m.group(1), "chamada", "estatica"))
        for m in _MAPSET.finditer(codigo):
            achadas.add((de, m.group(1), "usa_tela", None))
        for m in _CALL_DINAMICO.finditer(codigo):
            if m.group(1) != "USING":
                achadas.add((de, None, "chamada", "dinamica", n))
    return achadas


_SQL_BLOCO = re.compile(r"EXEC\s+SQL(.*?)END-EXEC", re.S)
_SQL_OPS = (
    (re.compile(r"\bINSERT\s+INTO\s+([A-Z][A-Z0-9_]*)"), "C"),
    (re.compile(r"\bUPDATE\s+([A-Z][A-Z0-9_]*)"), "U"),
    (re.compile(r"\bDELETE\s+FROM\s+([A-Z][A-Z0-9_]*)"), "D"),
    (re.compile(r"\b(?:FROM|JOIN)\s+([A-Z][A-Z0-9_]*)"), "R"),
)


def crud_do_programa(rel: str) -> dict[str, set[str]]:
    """Tabela -> letras C/R/U/D, a partir dos blocos EXEC SQL (sem comentários)."""
    codigo = "\n".join(
        linha[7:72] for linha in linhas(rel) if not eh_comentario_cobol(linha)
    )
    ops: dict[str, set[str]] = {}
    for bloco in _SQL_BLOCO.findall(codigo):
        delete_de = {m.group(1) for m in _SQL_OPS[2][0].finditer(bloco)}
        for padrao, letra in _SQL_OPS:
            for m in padrao.finditer(bloco):
                tabela = m.group(1)
                if tabela == "OF":
                    continue  # FOR UPDATE OF, em cursor
                if letra == "R" and tabela in delete_de:
                    continue  # o FROM do DELETE não é leitura
                ops.setdefault(tabela, set()).add(letra)
    return ops


def letras(op: str | dict) -> set[str]:
    return set(op["op"] if isinstance(op, dict) else op)


# --------------------------------------------------------------------------- autoria

_AUTHOR = re.compile(r"^\s+AUTHOR\.\s+(.+?)\.\s*$")
_DATE_WRITTEN = re.compile(r"^\s+DATE-WRITTEN\.\s+(\d{2})/(\d{4})\.\s*$")
_ALTERADO = re.compile(r"^ {6}\*.*\bALTERADO\s+([A-Z][A-Z.]*[A-Z])\s+(\d{2})/(\d{4})\b")


def decada(ano: int) -> str:
    if ano < 2000:
        return "1989-1999"
    inicio = ano // 10 * 10
    return f"{inicio}-{inicio + 9}"


def autoria_do_programa(rel: str) -> tuple[Counter, Counter]:
    """(linhas por autor, linhas por década), pela regra da seção 5.3 da spec.

    AUTHOR. e DATE-WRITTEN. dão o padrão; cada marcador ALTERADO vale da sua
    linha até o próximo marcador.
    """
    todas = linhas(rel)
    autor = data = None
    for linha in todas:
        if m := _AUTHOR.match(linha):
            autor = m.group(1)
        if m := _DATE_WRITTEN.match(linha):
            data = int(m.group(2))
    if autor is None or data is None:
        raise AssertionError(f"{rel}: falta AUTHOR. ou DATE-WRITTEN. no formato MM/AAAA")
    por_autor: Counter = Counter()
    por_decada: Counter = Counter()
    for linha in todas:
        if m := _ALTERADO.match(linha):
            autor, data = m.group(1), int(m.group(3))
        por_autor[autor] += 1
        por_decada[decada(data)] += 1
    return por_autor, por_decada


# --------------------------------------------------------------------------- croqui

_CODE = re.compile(
    r"'(?P<nome>[\w.]+)':\s*\{start:(?P<inicio>\d+),\s*path:'(?P<caminho>[^']+)'.*?src:\s*`(?P<src>.*?)`\}",
    re.S,
)
_REGRA = re.compile(
    r"\{id:'(?P<id>RN-\d+)', cap:'(?P<cap>\w+)', txt:'(?P<txt>(?:[^'\\]|\\.)*)', "
    r"f:'(?P<f>[\w.]+)', a:(?P<a>\d+), b:(?P<b>\d+)(?:, extra:'(?P<extra>[^']+)')?(?P<resto>[^}]*)\}"
)


def croqui() -> str:
    return CROQUI.read_text(encoding="utf-8")


def trechos_do_croqui() -> list[dict]:
    bloco = croqui().split("const CODE = {", 1)[1].split("\n};", 1)[0]
    return [
        {"nome": m["nome"], "inicio": int(m["inicio"]), "caminho": m["caminho"], "linhas": m["src"].split("\n")}
        for m in _CODE.finditer(bloco)
    ]


def regras_do_croqui() -> list[dict]:
    bloco = croqui().split("const RULES = [", 1)[1].split("\n];", 1)[0]
    regras = []
    for m in _REGRA.finditer(bloco):
        resto = m["resto"]
        regras.append(
            {
                "id": m["id"],
                "cap": m["cap"],
                "txt": m["txt"].replace("\\'", "'"),
                "arquivo": m["f"],
                "de": int(m["a"]),
                "ate": int(m["b"]),
                "extra": m["extra"],
                "conflito": "conflict:true" in resto,
                "revisao": "review:true" in resto,
                "morta": "dead:true" in resto,
            }
        )
    return regras


def crud_do_croqui() -> tuple[list[str], list[tuple[str, dict[str, str]]]]:
    """(colunas, [(programa, {tabela: valor})]) da matriz da camada 3 do croqui."""
    corpo = croqui().split("function r3(", 1)[1].split("const cell", 1)[0]
    colunas = re.findall(r"'([A-Z_]+)'", re.search(r"const cols=\[(.*?)\];", corpo).group(1))
    linhas_ = []
    for prog, mapa in re.findall(r"\['(\w+)','[^']*',\{([^}]*)\}\]", corpo):
        valores = {colunas[int(i)]: v for i, v in re.findall(r"(\d+):'([^']+)'", mapa)}
        linhas_.append((prog, valores))
    return colunas, linhas_
