# mini-SIGECC

Sistema legado **100% fictício** de conta corrente, escrito para o Scionforge. Nenhuma linha vem de cliente real: nomes, CPFs (todos com dígito verificador inválido), e-mails (`exemplo.invalid`) e senhas (sentinelas `SGCFICT01` a `SGCFICT07`) foram inventados.

Especificação: [planejamento/fase-2-mini-sigecc.md](../../planejamento/fase-2-mini-sigecc.md).

## O que tem aqui

| Caminho | O que é | Vai para o motor? |
|---|---|---|
| `SIGECC/` | O código: 17 programas COBOL, 6 copybooks, 5 jobs e 1 PROC, 9 tabelas DB2, 5 telas BMS e o CSD, mais configuração, massa de teste, documentação e um binário | Sim, como `.zip` |
| `evidencias.yaml` | O que o código não diz: durações, parâmetros em produção, volumes, pessoas | Opcional, junto com o `.zip` |
| `gabarito.yaml` | As respostas certas das Fases 2 a 5 | **Nunca** |
| `*.schema.json` | Formato do gabarito e das evidências | Não |
| `gerador/` | Scripts que recriam `SIGECC/` e os dois YAML | Não |

## Gerar o .zip

Da raiz do repositório, no PowerShell:

```powershell
Compress-Archive -Path examples/mini-sigecc/SIGECC/* -DestinationPath mini-sigecc.zip -Force
```

## Mudar o mini-SIGECC

1. Ajuste `gerador/gerar_mini_sigecc.py` (código) e, se preciso, `gerador/gerar_gabarito.py` (respostas).
2. Rode os dois, da raiz: `python examples/mini-sigecc/gerador/gerar_mini_sigecc.py` e depois `python examples/mini-sigecc/gerador/gerar_gabarito.py`.
3. Rode `python -m pytest tests/examples`. Os testes conferem o gabarito contra o código e contra o croqui, sem usar o motor.

Os oito trechos de código do croqui são copiados de `prototipo/scionforge-croqui.html` e ficam nas mesmas linhas que ele cita. Cerca de 69% das linhas de programa são rotinas auxiliares geradas, sem regra de negócio, que existem para manter essas linhas.
