"""Leva a referência e o sistema ao mesmo ponto da jornada e lê o texto visível.

A referência (croqui v1.1) roda sozinha no navegador, com `setTimeout`; o relógio
do Playwright a acelera. O sistema recebe os eventos do servidor, que roda com
pausas zero; o relógio do Playwright só acelera o que a tela anima sozinha.
Depois de cada ação, os dois lados avançam o relógio e esperam a mesma condição
na tela (decisão 14).
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

from playwright.sync_api import Page, expect

AVANCO_MS = 120_000
"""Tempo de relógio suficiente para a referência terminar qualquer camada, a 1×."""

# O innerText do Chrome lê o texto de dentro do SVG mesmo quando o grupo está com
# display:none ou transparente, e o mapa esconde os níveis de zoom assim. Esses
# grupos saem do documento durante a leitura e voltam logo depois.
# As animações de CSS correm no tempo real, fora do relógio do Playwright: são
# concluídas antes da leitura, para o texto não depender do instante.
_TEXTO_VISIVEL = """() => {
  document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} });
  const ocultos = [...document.querySelectorAll('#app svg *')].filter(el => {
    const cs = getComputedStyle(el);
    return cs.display === 'none' || cs.opacity === '0';
  }).filter((el, i, todos) => !todos.some(o => o !== el && o.contains(el)));
  const marcas = ocultos.map(el => { const m = document.createComment(''); el.replaceWith(m); return [m, el]; });
  const texto = ['#app', '#paletteBg', '#toast']
    .map(s => document.querySelector(s))
    .filter(el => el && !el.hidden)
    .map(el => el.innerText)
    .join('\\n');
  marcas.forEach(([m, el]) => m.replaceWith(el));
  return texto;
}"""

MASCARAS = (
    (re.compile(r"\b\d{1,2}:\d{2}\b"), "HH:MM"),
    (re.compile(r"#[0-9a-f]{6}\b"), "#hash"),
    (re.compile(r" "), " "),
)
"""Relógio e hashes mudam a cada execução: a spec manda mascarar (seção 8, T15)."""


def normalizar(texto: str, ignorar: tuple[re.Pattern[str], ...] = ()) -> list[str]:
    for padrao, troca in MASCARAS:
        texto = padrao.sub(troca, texto)
    for padrao in ignorar:
        texto = padrao.sub("", texto)
    linhas = (re.sub(r"[ \t]+", " ", linha).strip() for linha in texto.splitlines())
    return [linha for linha in linhas if linha]


@dataclass
class Lado:
    nome: str
    pagina: Page

    def avancar(self, ms: int = AVANCO_MS) -> None:
        self.pagina.clock.run_for(ms)

    def clicar(self, seletor: str, *, avancar: int = AVANCO_MS) -> None:
        try:
            self.pagina.locator(seletor).first.click(timeout=10_000)
        except Exception as erro:
            raise AssertionError(f"{self.nome}: não deu para clicar em {seletor}") from erro
        if avancar:
            self.avancar(avancar)

    def esperar(self, seletor: str, timeout: float = 20_000) -> None:
        expect(self.pagina.locator(seletor).first).to_be_visible(timeout=timeout)
        # O que a tela anima sozinha depois do último evento termina aqui.
        self.avancar(5_000)

    def texto(self, ignorar: tuple[re.Pattern[str], ...] = ()) -> list[str]:
        return normalizar(self.pagina.evaluate(_TEXTO_VISIVEL), ignorar)


@dataclass
class Comparacao:
    referencia: Lado
    sistema: Lado
    diferencas: list[str] = field(default_factory=list)

    @property
    def lados(self) -> tuple[Lado, Lado]:
        return self.referencia, self.sistema

    def clicar(self, seletor: str, *, avancar: int = AVANCO_MS) -> None:
        for lado in self.lados:
            lado.clicar(seletor, avancar=avancar)

    def esperar(self, seletor: str) -> None:
        for lado in self.lados:
            lado.esperar(seletor)

    def tecla(self, tecla: str) -> None:
        for lado in self.lados:
            lado.pagina.keyboard.press(tecla)
            lado.avancar(1_000)

    def conferir(self, ponto: str, ignorar: tuple[re.Pattern[str], ...] = ()) -> None:
        """Guarda a diferença em vez de parar: o teste mostra todas de uma vez."""
        esperado = self.referencia.texto(ignorar)
        obtido = self.sistema.texto(ignorar)
        if esperado != obtido:
            diff = "\n".join(difflib.unified_diff(esperado, obtido, "referência", "sistema", lineterm="", n=1))
            self.diferencas.append(f"--- {ponto} ---\n{diff}")
