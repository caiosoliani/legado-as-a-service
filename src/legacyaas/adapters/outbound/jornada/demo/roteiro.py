"""Contrato do roteiro da demonstração e a leitura dos arquivos JSON.

O roteiro saiu de dentro do croqui (spec da Fase 1, seção 5). Cada arquivo tem
um modelo aqui; ao carregar, além do formato, conferimos se as referências
fecham: toda citação aponta para um trecho de código que existe, toda sugestão
narrada está declarada, toda regra pertence a uma capacidade do mapa. Um roteiro
quebrado não chega a rodar: falha ao carregar, dizendo onde.

Marcação dos textos (decisão 2 da PR 6): `**negrito**`, listas com `- ` no início
da linha, parágrafos separados por linha em branco e marcadores `{{c1}}` que
apontam para `refs`. Nenhum HTML: a tela escapa todo o resto.
"""

from __future__ import annotations

import copy
import json
import pathlib
import re
from typing import Annotated, Any, Iterator, Literal, Mapping, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

PASTA_DO_ROTEIRO = pathlib.Path(__file__).resolve().parent / "roteiro"
CAMADAS = range(6)
MARCADOR = re.compile(r"\{\{(\w+)\}\}")


class RoteiroInvalido(ValueError):
    """O roteiro não segue o contrato. A mensagem lista todos os problemas encontrados."""


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ------------------------------------------------------------ fonte


class Trecho(_Modelo):
    caminho: str
    inicio: int
    total_linhas: int
    autor: str
    linhas: list[str]

    @property
    def fim(self) -> int:
        return self.inicio + len(self.linhas) - 1


class ArquivoDaArvore(_Modelo):
    nome: str
    dominio: str
    hotspot: bool = False
    segredo: bool = False


class Pasta(_Modelo):
    pasta: str
    arquivos: list[ArquivoDaArvore]
    mais: int = 0


class Etapa(_Modelo):
    etapa: str
    resultado: str


class Fonte(_Modelo):
    nome: str
    ramo: str
    resumo: dict[str, Any]
    preparacao: list[Etapa]
    arvore: list[Pasta]
    codigo: dict[str, Trecho]

    def arquivos(self) -> set[str]:
        return {a.nome for p in self.arvore for a in p.arquivos} | set(self.codigo)


# ------------------------------------------------------------ textos e referências


class Ref(_Modelo):
    """Citação de código (`arquivo`, `de`, `ate`, `regra`) ou segredo mascarado (`rotulo`)."""

    tipo: Literal["citacao", "segredo"] = "citacao"
    arquivo: str | None = None
    de: int | None = None
    ate: int | None = None
    regra: str | None = None
    rotulo: str | None = None

    @model_validator(mode="after")
    def _campos_do_tipo(self) -> Ref:
        if self.tipo == "citacao" and not self.arquivo:
            raise ValueError("citação sem arquivo")
        if self.tipo == "segredo" and not self.rotulo:
            raise ValueError("segredo sem rótulo")
        return self


class Contagem(_Modelo):
    total: int
    unidade: str


class Ferramenta(_Modelo):
    nome: str
    argumento: str
    resultado: str | None = None
    contagem: Contagem | None = None
    pausa_ms: int = 0


class Destaque(_Modelo):
    estilo: Literal["bom", "perigo"]
    icone: str
    titulo: str


class Condicao(_Modelo):
    camada: int
    versao_aprovada: int


class Alternativa(_Modelo):
    se: Condicao
    texto: str


class PassoDisse(_Modelo):
    tipo: Literal["agente_disse"]
    texto: str
    refs: dict[str, Ref] = {}
    destaque: Destaque | None = None
    pausa_ms: int = 0


class PassoPensou(_Modelo):
    tipo: Literal["agente_pensou"]
    texto: str
    segundos: int
    alternativas: list[Alternativa] = []


class PassoFerramenta(Ferramenta):
    tipo: Literal["ferramenta"]


class PassoSugestao(_Modelo):
    tipo: Literal["sugestao"]
    id: str
    pausa_ms: int = 0


class PassoIncertezas(_Modelo):
    """Emite, uma a uma, as incertezas declaradas para a camada em incertezas.json."""

    tipo: Literal["incertezas"]


PassoDoRoteiro = Annotated[
    Union[PassoDisse, PassoPensou, PassoFerramenta, PassoSugestao, PassoIncertezas],
    Field(discriminator="tipo"),
]


class ReacaoPorRegra(_Modelo):
    resultado: str
    resposta: str


class ReacaoACorrecao(_Modelo):
    ferramenta: Ferramenta
    resposta: str
    por_regra: dict[str, ReacaoPorRegra] = {}


class Reacoes(_Modelo):
    correcao: ReacaoACorrecao
    convivencia: str
    conclusao: str


class Narrativa(_Modelo):
    camadas: dict[int, list[PassoDoRoteiro]]
    reacoes: Reacoes


# ------------------------------------------------------------ gates, sugestões, ajustes, conversa


class Gate(_Modelo):
    titulo: str
    itens: list[str]
    confianca: float
    botao: str
    ajustes: list[str] = []
    ajuste_principal: int | None = None


class Sugestao(_Modelo):
    camada: int
    tipo: str
    titulo: str
    descricao: str
    referencia: str
    risco: int
    esforco: str


class Reconhece(_Modelo):
    """O pedido aplica o ajuste principal se citar o alvo e a ação (expressões regulares)."""

    alvo: str
    acao: str


class Operacao(_Modelo):
    op: Literal["remover", "incluir", "alterar"]
    lista: str
    id: str | None = None
    item: dict[str, Any] | None = None
    campos: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _campos_da_operacao(self) -> Operacao:
        exigido = {"remover": self.id, "incluir": self.item, "alterar": self.id and self.campos}[self.op]
        if not exigido:
            raise ValueError(f"operação {self.op} incompleta")
        return self


class AjusteDaCamada(_Modelo):
    reconhece: Reconhece
    ferramentas: list[Ferramenta]
    resposta: str
    operacoes: list[Operacao]

    def incluidos(self, lista: str) -> list[dict[str, Any]]:
        return [op.item for op in self.operacoes if op.op == "incluir" and op.lista == lista]


class GerarDeNovo(_Modelo):
    ferramenta: Ferramenta
    resposta: str


class Ajustes(_Modelo):
    camadas: dict[int, AjusteDaCamada]
    recusa: str
    recusa_sem_ajuste: str
    sem_mudanca: str
    gerar_de_novo: GerarDeNovo


class RespostaRoteirizada(_Modelo):
    padrao: str
    texto: str
    refs: dict[str, Ref] = {}


class Conversa(_Modelo):
    busca: Ferramenta
    respostas: list[RespostaRoteirizada]
    sem_evidencia: str


# ------------------------------------------------------------ entidades das camadas (só validação)


class Hotspot(_Modelo):
    nivel: Literal["danger", "warn"]
    texto: str


class Capacidade(_Modelo):
    id: str
    nome: str
    dominio: str
    programas: int
    linhas: str
    risco: int = Field(ge=1, le=5)
    descricao: str
    arquivos: list[str] = []
    regras: list[str] = []
    hotspot: Hotspot | None = None
    morta: bool = False
    rotulo_curto: str | None = None
    """Nome curto para as pílulas de diferença, quando o nome inteiro é longo demais."""


class Componente(_Modelo):
    id: str
    nome: str
    tipo: Literal["tx", "prog", "table", "job", "copy"]
    dominio: str
    descricao: str
    capacidade: str
    arquivos: list[str] = []
    regras: list[str] = []
    hotspot: Hotspot | None = None
    morto: bool = False


class Origem(_Modelo):
    arquivo: str
    de: int
    ate: int


class LinhaExtra(_Modelo):
    arquivo: str
    linha: int


class RegraDoRoteiro(_Modelo):
    id: str
    capacidade: str
    texto: str
    origem: Origem
    extra: LinhaExtra | None = None
    confianca: float = Field(ge=0, le=1)
    conflito_com: str | None = None
    inativa: bool = False
    revisao: bool = False


# ------------------------------------------------------------ o roteiro inteiro


class Roteiro:
    def __init__(
        self,
        *,
        fonte: Fonte,
        camadas: dict[int, dict[str, Any]],
        narrativa: Narrativa,
        gates: dict[int, Gate],
        sugestoes: dict[str, Sugestao],
        incertezas: dict[int, list[str]],
        ajustes: Ajustes,
        conversa: Conversa,
    ) -> None:
        self.fonte = fonte
        self.camadas = camadas
        self.narrativa = narrativa
        self.gates = gates
        self.sugestoes = sugestoes
        self.incertezas = incertezas
        self.textos_de_ajuste = ajustes
        self.ajustes = ajustes.camadas
        self.conversa = conversa

    def textos_com_refs(self) -> Iterator[tuple[str, str, Mapping[str, Ref]]]:
        """(onde, texto, refs) de tudo o que o agente pode dizer com marcadores."""
        for camada, passos in self.narrativa.camadas.items():
            for i, passo in enumerate(passos):
                if isinstance(passo, PassoDisse):
                    yield f"narrativa, camada {camada}, passo {i}", passo.texto, passo.refs
        for i, resposta in enumerate(self.conversa.respostas):
            yield f"conversa, resposta {i}", resposta.texto, resposta.refs

    def todas_as_referencias(self) -> list[tuple[str, Ref]]:
        refs = [(onde, ref) for onde, _, rs in self.textos_com_refs() for ref in rs.values()]
        for regra in self.camadas[4]["regras"]:
            o = regra["origem"]
            refs.append((f"regra {regra['id']}", Ref(arquivo=o["arquivo"], de=o["de"], ate=o["ate"], regra=regra["id"])))
            if "extra" in regra:
                e = regra["extra"]
                refs.append((f"regra {regra['id']}", Ref(arquivo=e["arquivo"], de=e["linha"], ate=e["linha"])))
        return refs

    def capacidades_possiveis(self) -> set[str]:
        """As do mapa v1 e as que o ajuste da camada 1 pode incluir."""
        ids = {c["id"] for c in self.camadas[1]["capacidades"]}
        if 1 in self.ajustes:
            ids |= {c["id"] for c in self.ajustes[1].incluidos("capacidades")}
        return ids


def ler_arquivos(pasta: pathlib.Path = PASTA_DO_ROTEIRO) -> dict[str, Any]:
    """O conteúdo cru de cada arquivo JSON, pelo nome do arquivo."""
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(pasta.glob("*.json"))}


def carregar_roteiro(pasta: pathlib.Path = PASTA_DO_ROTEIRO) -> Roteiro:
    return validar_roteiro(ler_arquivos(pasta))


def validar_roteiro(dados: Mapping[str, Any]) -> Roteiro:
    dados = copy.deepcopy(dict(dados))
    try:
        roteiro = Roteiro(
            fonte=_ler(Fonte, dados, "fonte.json"),
            camadas={n: dados[f"camada-{n}.json"] for n in CAMADAS},
            narrativa=_ler(Narrativa, dados, "narrativa.json"),
            gates={int(n): Gate.model_validate(g) for n, g in dados["gates.json"].items()},
            sugestoes={s: Sugestao.model_validate(v) for s, v in dados["sugestoes.json"].items()},
            incertezas={int(n): list(v) for n, v in dados["incertezas.json"].items()},
            ajustes=_ler(Ajustes, dados, "ajustes.json"),
            conversa=_ler(Conversa, dados, "conversa.json"),
        )
    except KeyError as erro:
        raise RoteiroInvalido(f"falta o arquivo {erro}") from None
    except ValidationError as erro:
        raise RoteiroInvalido(str(erro)) from None
    problemas = _conferir(roteiro)
    if problemas:
        raise RoteiroInvalido("roteiro inválido:\n- " + "\n- ".join(problemas))
    return roteiro


def _ler(modelo: type[_Modelo], dados: Mapping[str, Any], arquivo: str) -> Any:
    try:
        return modelo.model_validate(dados[arquivo])
    except ValidationError as erro:
        raise RoteiroInvalido(f"{arquivo}: {erro}") from None


# ------------------------------------------------------------ referências cruzadas


def _conferir(r: Roteiro) -> list[str]:
    problemas: list[str] = []
    for nome, chaves in [
        ("narrativa", r.narrativa.camadas),
        ("gates", r.gates),
        ("incertezas", r.incertezas),
    ]:
        if sorted(chaves) != list(CAMADAS):
            problemas.append(f"{nome} precisa ter as camadas 0 a 5")
    for n in CAMADAS:
        if "indicadores" not in r.camadas[n]:
            problemas.append(f"camada-{n}.json sem indicadores")

    problemas += _conferir_textos(r)
    problemas += _conferir_sugestoes(r)
    problemas += _conferir_entidades(r)
    problemas += _conferir_ajustes(r)
    return problemas


def _conferir_textos(r: Roteiro) -> list[str]:
    problemas = []
    for onde, texto, refs in r.textos_com_refs():
        usados = set(MARCADOR.findall(texto))
        problemas += [f"{onde}: marcador {m} sem referência" for m in sorted(usados - set(refs))]
        problemas += [f"{onde}: referência {m} não usada no texto" for m in sorted(set(refs) - usados)]
    for onde, ref in r.todas_as_referencias():
        problemas += _conferir_ref(r.fonte, onde, ref)
    return problemas


def _conferir_ref(fonte: Fonte, onde: str, ref: Ref) -> list[str]:
    if ref.tipo != "citacao":
        return []
    if ref.de is None:
        return [] if ref.arquivo in fonte.arquivos() else [f"{onde}: {ref.arquivo} não está no repositório"]
    trecho = fonte.codigo.get(ref.arquivo)
    if trecho is None:
        return [f"{onde}: {ref.arquivo} não tem trecho de código no roteiro"]
    ate = ref.ate if ref.ate is not None else ref.de
    if not trecho.inicio <= ref.de <= ate <= trecho.fim:
        return [f"{onde}: {ref.arquivo}:{ref.de}-{ate} fora do trecho {trecho.inicio}-{trecho.fim}"]
    return []


def _conferir_sugestoes(r: Roteiro) -> list[str]:
    problemas = []
    for camada, passos in r.narrativa.camadas.items():
        for passo in passos:
            if isinstance(passo, PassoSugestao):
                s = r.sugestoes.get(passo.id)
                if s is None:
                    problemas.append(f"narrativa, camada {camada}: sugestão {passo.id} não declarada")
                elif s.camada != camada:
                    problemas.append(f"sugestão {passo.id} é da camada {s.camada}, narrada na {camada}")
            if isinstance(passo, PassoPensou):
                problemas += [
                    f"narrativa, camada {camada}: alternativa depende da camada {a.se.camada}, que não vem antes"
                    for a in passo.alternativas
                    if a.se.camada >= camada
                ]
    return problemas


def _conferir_entidades(r: Roteiro) -> list[str]:
    problemas = []
    arquivos = r.fonte.arquivos()
    try:
        caps = [Capacidade.model_validate(c) for c in r.camadas[1]["capacidades"]]
        caps += [Capacidade.model_validate(c) for c in r.ajustes[1].incluidos("capacidades")] if 1 in r.ajustes else []
        comps = [Componente.model_validate(c) for c in r.camadas[2]["componentes"]]
        regras = [RegraDoRoteiro.model_validate(x) for x in r.camadas[4]["regras"]]
    except (KeyError, ValidationError) as erro:
        return [f"conteúdo das camadas: {erro}"]

    ids_caps = r.capacidades_possiveis()
    ids_regras = {x.id for x in regras}
    for regra in regras:
        if regra.capacidade not in ids_caps:
            problemas.append(f"regra {regra.id}: capacidade {regra.capacidade} não existe")
        if regra.conflito_com and regra.conflito_com not in ids_regras:
            problemas.append(f"regra {regra.id}: conflita com {regra.conflito_com}, que não existe")
    for item in caps + comps:
        problemas += [f"{item.id}: arquivo {a} não está no repositório" for a in item.arquivos if a not in arquivos]
        problemas += [f"{item.id}: regra {x} não existe" for x in item.regras if x not in ids_regras]
    for comp in comps:
        if comp.capacidade not in ids_caps:
            problemas.append(f"componente {comp.id}: capacidade {comp.capacidade} não existe")
    for ligacao in r.camadas[1].get("ligacoes", []):
        for ponta in (ligacao["de"], ligacao["para"]):
            if ponta not in ids_caps:
                problemas.append(f"ligação {ligacao['de']}→{ligacao['para']}: {ponta} não existe")
    return problemas


def _conferir_ajustes(r: Roteiro) -> list[str]:
    problemas = []
    for camada, ajuste in r.ajustes.items():
        gate = r.gates.get(camada)
        if gate is None or gate.ajuste_principal is None or gate.ajuste_principal >= len(gate.ajustes):
            problemas.append(f"ajuste da camada {camada} sem ajuste principal no gate")
        listas = {k for k, v in r.camadas[camada].items() if isinstance(v, list)}
        problemas += [
            f"ajuste da camada {camada}: lista {op.lista} não existe no conteúdo" for op in ajuste.operacoes if op.lista not in listas
        ]
        for expressao in (ajuste.reconhece.alvo, ajuste.reconhece.acao):
            try:
                re.compile(expressao)
            except re.error:
                problemas.append(f"ajuste da camada {camada}: expressão inválida {expressao!r}")
    if "{ajuste}" not in r.textos_de_ajuste.recusa:
        problemas.append("ajustes.json: a recusa precisa citar {ajuste}")
    return problemas


# ------------------------------------------------------------ texto visível


def texto_plano(texto: str, refs: Mapping[str, Any]) -> str:
    """O texto como a tela mostra, sem marcação: serve para comparar com o croqui.

    Uma citação aparece como o croqui a desenha (arquivo sem extensão e a
    primeira linha, como `CCEXT07:638`); um segredo, pelo rótulo.
    """

    def trocar(m: re.Match[str]) -> str:
        ref = refs[m.group(1)]
        ref = ref if isinstance(ref, Ref) else Ref.model_validate(ref)
        if ref.tipo == "segredo":
            return ref.rotulo or ""
        nome = re.sub(r"\.(cbl|jcl|cpy)$", "", ref.arquivo or "")
        return f"{nome}:{ref.de}" if ref.de is not None else nome

    linhas = MARCADOR.sub(trocar, texto).replace("**", "").split("\n")
    return "\n".join(linha.strip().removeprefix("- ") for linha in linhas if linha.strip())
