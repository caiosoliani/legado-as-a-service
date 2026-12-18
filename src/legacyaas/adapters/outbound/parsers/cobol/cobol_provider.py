"""Adaptador COBOL: normaliza fonte COBOL para a IR canônica (RF2/RNF4).

Implementação line-based, determinística e sem dependências externas — adequada
a uma PoC gratuita e portátil. Uma versão de produção usaria uma gramática formal
(ANTLR/Koopa) para cobrir toda a sintaxe; aqui cobrimos o suficiente para
demonstrar a engenharia reversa: divisões, parágrafos, itens de dado (PIC) e o
grafo de dependências (PERFORM/CALL).

Este é UM detalhe de infraestrutura por trás do port `LanguageProvider`. O
núcleo não sabe que ele existe.
"""

from __future__ import annotations

import re

from legacyaas.adapters.outbound.parsers.cobol.pic import pic_to_canonical
from legacyaas.domain.model.ir import (
    CanonicalModel,
    ControlFlowNode,
    DataElement,
    Dependency,
    SourceCitation,
    SourceUnit,
)
from legacyaas.domain.model.project import SourceProject

_LANGUAGE = "cobol"

# Um parágrafo é um rótulo isolado seguido de ponto (ex.: "CALC-TARIFA.").
# Nomes COBOL podem começar por número (1300-COMPUTE-INTEREST), mas têm ao menos uma letra.
_NAME = r"(?=[A-Z0-9-]*[A-Z])[A-Z0-9][A-Z0-9-]*"
_PARAGRAPH = re.compile(rf"^({_NAME})\.\s*$", re.IGNORECASE)
# Item de dado com PIC (ex.: "01 WS-SALDO PIC S9(7)V99.").
_DATA_ITEM = re.compile(r"^\d{2}\s+([A-Z][A-Z0-9-]*)\s+.*?PIC\s+([A-Z0-9()SV.]+)", re.IGNORECASE)
_PERFORM = re.compile(rf"\bPERFORM\s+({_NAME})", re.IGNORECASE)
_CALL = re.compile(rf"\bCALL\s+'?({_NAME})'?", re.IGNORECASE)

# Rótulos que parecem parágrafos mas são fechamentos/verbos de COBOL.
_NOT_PARAGRAPHS = {"GOBACK", "EXIT", "CONTINUE", "STOP"}


def _strip_sequence_area(line: str) -> str:
    """Remove a área de sequência (colunas 1-6) do COBOL de formato fixo."""
    if len(line) >= 7 and (line[:6].isdigit() or line[:6].isspace()):
        return line[6:]
    return line


class CobolLanguageProvider:
    def supports(self, project: SourceProject) -> bool:
        if (project.language_hint or "").lower() == _LANGUAGE:
            return True
        for file in project.files:
            if file.name.lower().endswith((".cbl", ".cob", ".cpy")):
                return True
            if "IDENTIFICATION DIVISION" in file.content.upper():
                return True
        return False

    def parse(self, project: SourceProject) -> CanonicalModel:
        units: list[SourceUnit] = []
        data_elements: list[DataElement] = []
        control_flow: list[ControlFlowNode] = []
        dependencies: list[Dependency] = []

        for file in project.files:
            self._parse_file(file.name, file.content, units, data_elements, control_flow, dependencies)

        return CanonicalModel(
            project_id=project.id,
            units=tuple(units),
            data_elements=tuple(data_elements),
            control_flow=tuple(control_flow),
            dependencies=tuple(dependencies),
        )

    def _parse_file(
        self,
        filename: str,
        content: str,
        units: list[SourceUnit],
        data_elements: list[DataElement],
        control_flow: list[ControlFlowNode],
        dependencies: list[Dependency],
    ) -> None:
        division = ""  # "", "identification", "data", "procedure"
        current_paragraph: str | None = None
        paragraphs_in_file = 0

        for lineno, raw in enumerate(content.splitlines(), start=1):
            code = _strip_sequence_area(raw).strip()
            if not code or code.startswith("*"):
                continue

            upper = code.upper()
            if "DIVISION" in upper:
                if upper.startswith("IDENTIFICATION"):
                    division = "identification"
                elif upper.startswith("DATA"):
                    division = "data"
                elif upper.startswith("PROCEDURE"):
                    division = "procedure"
                continue

            if division == "data":
                match = _DATA_ITEM.match(code)
                if match:
                    canonical_type, length = pic_to_canonical(match.group(2))
                    data_elements.append(
                        DataElement(
                            name=match.group(1).upper(),
                            canonical_type=canonical_type,
                            length=length,
                            origin=SourceCitation(filename, lineno, lineno),
                        )
                    )
                continue

            if division == "procedure":
                para_match = _PARAGRAPH.match(code)
                name = para_match.group(1).upper() if para_match else None
                if name and name not in _NOT_PARAGRAPHS and not name.startswith("END-"):
                    current_paragraph = name
                    paragraphs_in_file += 1
                    units.append(SourceUnit(name=name, language=_LANGUAGE, line_count=1))
                    control_flow.append(ControlFlowNode(id=name, label=name, kind="unit"))
                    continue

                source = current_paragraph or filename
                for target in _PERFORM.findall(code):
                    dependencies.append(Dependency(source, target.upper(), "perform"))
                for target in _CALL.findall(code):
                    dependencies.append(Dependency(source, target.upper(), "call"))

        # Fallback: nenhum parágrafo detectado -> uma unidade a nível de arquivo,
        # garantindo a invariante universal "≥ 1 unidade" do contrato.
        if paragraphs_in_file == 0:
            units.append(
                SourceUnit(
                    name=filename,
                    language=_LANGUAGE,
                    line_count=content.count("\n") + 1,
                )
            )
