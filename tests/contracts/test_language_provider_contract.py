"""Suite de contrato reutilizável para QUALQUER LanguageProvider.

Estas são as INVARIANTES UNIVERSAIS que todo adaptador de linguagem deve honrar,
independentemente de ser COBOL, Delphi ou um fake. Quando plugamos o adaptador
COBOL real, ele herda esta mesma suite — é assim que provamos, de forma
executável, que o agnosticismo se sustenta na prática.

NOTA (evolução via TDD): a versão anterior assumia "1 unidade por arquivo", o que
só valia para o fake. O parser COBOL real emite 1 unidade por parágrafo. O
contrato foi relaxado para invariantes que valem para qualquer linguagem.
"""

from __future__ import annotations

import pytest

from legacyaas.domain.model.ir import CanonicalModel
from legacyaas.domain.model.project import SourceFile, SourceProject
from legacyaas.domain.ports import LanguageProvider
from tests.fakes import FakeLanguageProvider


class LanguageProviderContract:
    """Herde, implemente `provider()` e `sample_project()` para validar um adaptador."""

    def provider(self) -> LanguageProvider:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def sample_project(self) -> SourceProject:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def test_satisfies_protocol(self) -> None:
        assert isinstance(self.provider(), LanguageProvider)

    def test_parse_returns_canonical_model(self) -> None:
        model = self.provider().parse(self.sample_project())
        assert isinstance(model, CanonicalModel)

    def test_model_preserves_project_identity(self) -> None:
        project = self.sample_project()
        assert self.provider().parse(project).project_id == project.id

    def test_produces_at_least_one_unit(self) -> None:
        model = self.provider().parse(self.sample_project())
        assert len(model.units) >= 1

    def test_units_have_names_and_language_labels(self) -> None:
        model = self.provider().parse(self.sample_project())
        assert all(u.name and u.language for u in model.units)


class TestFakeLanguageProvider(LanguageProviderContract):
    def provider(self) -> LanguageProvider:
        return FakeLanguageProvider(language="fake")

    def sample_project(self) -> SourceProject:
        return SourceProject(
            name="demo",
            files=[
                SourceFile(name="A.src", content="linha 1\nlinha 2"),
                SourceFile(name="B.src", content="única linha"),
            ],
        )

    def test_fake_maps_one_unit_per_file(self) -> None:
        # Comportamento específico do fake (não é invariante universal).
        model = self.provider().parse(self.sample_project())
        assert {u.name for u in model.units} == {"A.src", "B.src"}
