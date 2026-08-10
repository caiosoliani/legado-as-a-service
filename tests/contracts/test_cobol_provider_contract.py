"""O adaptador COBOL real deve satisfazer o MESMO contrato de LanguageProvider."""

from legacyaas.adapters.outbound.parsers.cobol.cobol_provider import CobolLanguageProvider
from legacyaas.domain.model.project import SourceFile, SourceProject
from legacyaas.domain.ports import LanguageProvider
from tests.contracts.test_language_provider_contract import LanguageProviderContract

COBOL = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. DEMO.
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM SUB-PARA.
       SUB-PARA.
           DISPLAY 'OK'.
"""


class TestCobolLanguageProvider(LanguageProviderContract):
    def provider(self) -> LanguageProvider:
        return CobolLanguageProvider()

    def sample_project(self) -> SourceProject:
        return SourceProject(name="demo", files=[SourceFile("DEMO.cbl", COBOL)])
