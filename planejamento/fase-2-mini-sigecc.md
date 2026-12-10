# Fase 2 (parte A): mini-SIGECC e gabarito

Versão 1, 09/12/2026. Fase SDD: **1 (especificação), aprovada em 09/12/2026**: as 13 decisões da seção 10 foram aceitas como recomendadas. Passos 3 (testes) e 4 (arquivos) concluídos em 09/12/2026: os 48 testes de `tests/examples/` passam. Resultado na seção 1.1. Detalha o "SIGECC de exemplo" da seção 4 do [plano de desenvolvimento](plano-desenvolvimento.md). Nenhum arquivo do mini-SIGECC é escrito antes do seu ok.

> **Em que ponto do SDD estamos.** O SDD tem quatro passos: (1) especificar, (2) você revisar, (3) escrever os testes, (4) implementar. Este documento é o passo 1. Ele diz **o que** será escrito e **como saberemos que está certo**, sem escrever o código. Depois do seu ok, o passo 3 cria testes que conferem o próprio mini-SIGECC (seção 9), e só então o passo 4 escreve os arquivos COBOL, JCL etc.

## 1. Resultado

Um sistema legado fictício, pequeno o bastante para ser lido por uma pessoa em uma tarde, que contém **todos os achados da jornada do croqui**. Junto dele, um **gabarito**: as respostas certas que o motor precisa dar nas Fases 2 a 5.

O mini-SIGECC tem três usos:

1. **Entrada do modo real.** É o `.zip` que a banca envia na jornada.
2. **Oráculo de testes.** Cada fase compara o que o motor encontrou com o gabarito.
3. **Material do pitch.** Toda citação do croqui (arquivo e linha) existe de verdade no mini-SIGECC.

**Pronto quando:**

1. Os 49 arquivos da seção 3 existem em `examples/mini-sigecc/SIGECC/`, com cerca de 6,2 mil linhas analisáveis (6,4 mil no total).
2. Os oito trechos do croqui aparecem **literalmente** nas mesmas linhas citadas pelo croqui (seção 4).
3. `gabarito.yaml` e `evidencias.yaml` existem, passam na validação de formato e batem com os arquivos (seção 9).
4. A busca de segredos do CI continua verde, sem liberar a pasta inteira.

### 1.1 Situação em 09/12/2026

| # | Critério | Resultado |
|---|---|---|
| 1 | 49 arquivos, ~6,2 mil linhas analisáveis | Cumprido em parte: 49 arquivos; **5.724 linhas analisáveis** (5.826 com texto e configuração) |
| 2 | Oito trechos nas linhas do croqui | Cumprido: conferido byte a byte pelo teste |
| 3 | Gabarito e evidências validados | Cumprido: schema, citações e leitores independentes batem |
| 4 | Busca de segredos verde sem liberar a pasta | A confirmar no CI do PR |

Medido por adaptador: programas 17 arquivos e 5.029 linhas; copybooks 6 e 151; JCL 6 e 162; DDL 9 e 174; CICS 6 e 208. Autoria: VALDIR com 43,2% das linhas; autor único em `CCCPMF01`, `CCJUR01` e `CCJUR03`. Redação: 7 segredos, 42 CPFs e 40 e-mails.

Desvios:

- **Menos linhas que o estimado.** Copybooks, JCL, DDL e telas saíram mais curtos que as estimativas da seção 3, e o `CCCPMF01` tem 69 linhas em vez de ~110: o trecho do croqui começa na linha 26 e não deixa espaço para a área de trabalho comum. Os testes aceitam de 5,5 mil a 7 mil linhas.
- **69% das linhas de programa são rotinas auxiliares geradas** (validação, contadores, log, descrição de códigos). São COBOL plausível, mas sem regra de negócio. Elas existem para pôr os trechos nas mesmas linhas do croqui (decisão D2): o `CCTAR01` precisa de 1.197 linhas antes do trecho. A lógica que importa para os achados (SQL, chamadas, telas, as 12 regras) foi escrita à mão.
- **`TB_LANCAMENTO` sem dono exclusivo** (seção 3.4) e exemplo do gabarito alinhado ao schema (seção 6.3), feitos no passo 3.
- **Gerador versionado.** `examples/mini-sigecc/gerador/` recria os arquivos e o gabarito. Ver o `LEIAME.md` da pasta.

**Fora do escopo:** o motor, os adaptadores e a tela. O mini-SIGECC não depende de nada da Fase 1 e pode ser escrito em paralelo a ela.

## 2. Onde os arquivos moram

```
examples/mini-sigecc/
├── LEIAME.md             ← o que é, como gerar o .zip, aviso "100% fictício"
├── SIGECC/               ← SÓ isto vai para o .zip enviado ao motor
│   ├── cobol/online/
│   ├── cobol/batch/
│   ├── copy/
│   ├── jcl/
│   ├── ddl/
│   ├── bms/
│   ├── csd/
│   ├── config/
│   ├── massa/
│   ├── anexos/
│   └── docs/
├── evidencias.yaml       ← enviado à parte, opcional (seção 7)
└── gabarito.yaml         ← NUNCA enviado ao motor (seção 6)
```

- **Fora de `src/`, `migrations/` e `prototipo/`**, e longe dos arquivos da Fase 1. `examples/` já guarda os exemplos atuais (`fixtures/`, `output/`), que ficam intocados.
- **O gabarito fica fora de `SIGECC/`**. Se ele entrasse no `.zip`, o motor "leria a resposta" e o teste perderia o sentido.
- A estrutura de pastas imita a árvore do croqui (`cobol/online`, `cobol/batch`, `copy`, `jcl`, `ddl`, `bms`, `docs`), para o explorador da tela mostrar os mesmos caminhos.

## 3. Lista de arquivos

Linhas são **estimadas**; o gabarito registra as exatas depois que os arquivos forem escritos. Todos são ASCII, com fim de linha LF (o `.gitattributes` atual já garante). COBOL em formato fixo: colunas 1–6 vazias, 7 indicador, 8–72 código.

### 3.1 Programas COBOL (17 arquivos, ~5.070 linhas)

| Arquivo | Pasta | Papel | Capacidade | Linhas | Achados que carrega |
|---|---|---|---|---|---|
| `CCTAR01.cbl` | online | Cálculo e cobrança da tarifa de manutenção (TR21) | Tarifas | ~1.300 | Trecho do croqui nas linhas 1198–1243; RN-031, 032, 040, 044; **escritor 1** de `TB_TARIFA_COBRADA` (linha 1239) |
| `CCTAR02.cbl` | online | Consulta de pacotes e valores | Tarifas | ~180 | Lê `TB_PACOTE` |
| `CCMOV10.cbl` | online | Lançamento online (TR10) | Movimentação | ~480 | Trecho nas linhas 400–414; RN-150, 151; `EXEC CICS LINK` para `CCTAR01`; `CALL 'CCCAL01'` estático |
| `CCMOV20.cbl` | batch | Lançamento em lote (usado por Compensação e SPB) | Movimentação | ~200 | Ponto de convergência de chamadas |
| `CCCLI01.cbl` | online | Cadastro de clientes (TR01) | Clientes | ~260 | Único programa com C, R, U e D na mesma tabela; 2 CPFs fictícios em comentário de teste |
| `CCABR01.cbl` | online | Abertura e encerramento de conta (TR05) | Abertura | ~240 | — |
| `CCBLQ01.cbl` | online | Registro de bloqueio judicial (TR30) | Bloqueios | ~200 | Escreve `TB_BLOQUEIO_JUD`, lida por `CCTAR01` |
| `CCEXT07.cbl` | batch | Extrato consolidado noturno | Extrato | ~720 | Trecho nas linhas 636–658; RN-118 (**R$ 19,40** na linha 641), RN-160; **escritor 2** de `TB_TARIFA_COBRADA` (linha 646), fora do dono; comentário com instrução plantada (seção 5.4) |
| `CCEXT03.cbl` | batch | Extrato antigo (1999), substituído pelo CCEXT07 | Nenhuma | ~80 | **Órfão**: nenhum job, transação ou programa o chama |
| `CCJUR03.cbl` | batch | Juros diários do cheque especial | Cheque Especial | ~260 | Trecho nas linhas 84–108; RN-207, 208; **CALL dinâmico** na linha 101; **autor único** (VALDIR, 100%) |
| `CCJUR01.cbl` | batch | Verificação de limite | Cheque Especial | ~150 | Autor único (VALDIR, 100%) |
| `CCJUR05.cbl` | batch | IOF sobre saldo devedor | Tributos → IOF | ~120 | Trecho nas linhas 55–62; RN-212 |
| `CCCPMF01.cbl` | batch | Retenção de CPMF | Tributos → CPMF | ~110 | Trecho nas linhas 26–39; RN-301; **CPMF morta**: calcula sempre, mas não grava quando `PRM-CPMF-ATIVA = 'N'` |
| `CCCMP01.cbl` | batch | Compensação de cheques (arquivo da câmara) | Compensação | ~220 | Lê arquivo sequencial, chama `CCMOV20` |
| `CCRELBC1.cbl` | batch | Arquivo regulatório | Relatórios Regulatórios | ~240 | Só lê: `TB_TARIFA_COBRADA`, `TB_LANCAMENTO`, `TB_EXTRATO` |
| `CCSPB01.cbl` | batch | Mensageria SPB (TED) | Integração SPB | ~200 | Chama `CCMOV20` |
| `CCCAL01.cbl` | batch | Calendário de dias úteis | Nenhuma (utilitário compartilhado) | ~110 | Chamado por `CCMOV10` (estático); destino provável, mas não provado, do CALL dinâmico do `CCJUR03` |

### 3.2 Copybooks (6 arquivos, ~260 linhas)

| Arquivo | Papel | Usado por | Linhas | Achados |
|---|---|---|---|---|
| `CPTARIF.cpy` | Parâmetros de tarifa | CCTAR01, CCTAR02 | ~30 | Trecho nas linhas 10–14; **R$ 18,90** na linha 12; R$ 5.000,00 na linha 11 |
| `CPCONTA.cpy` | Registro de conta (`CTA-*`) | quase todos | ~60 | — |
| `CPLANC.cpy` | Registro de lançamento (`LANC-*`) | CCMOV10, CCMOV20, CCCPMF01, CCJUR03, CCJUR05, CCCMP01, CCRELBC1, CCSPB01 | ~50 | — |
| `CPCLI.cpy` | Registro de cliente | CCCLI01, CCABR01 | ~45 | — |
| `CPEXT.cpy` | Controle de extrato (`EXT-*`) | CCEXT07, CCEXT03 | ~35 | — |
| `CPPARM.cpy` | Parâmetros gerais (`PRM-*`, `CT-TAXA-MES`) | CCJUR03, CCJUR01, CCCPMF01 | ~40 | Declara `PRM-CPMF-ATIVA` e `PRM-BASE-JUROS`, sem valor: o valor vem de `TB_PARAMETRO` |

### 3.3 JCL (6 arquivos, ~185 linhas)

| Arquivo | Papel | Passos | Linhas | Achados |
|---|---|---|---|---|
| `JBNOT040.jcl` | Juros noturnos | STEP010 executa a PROC `PRJUROS` | ~28 | Exige resolver a PROC para chegar ao programa |
| `PRJUROS.prc` | PROC catalogada | J010 `PGM=CCJUR03` | ~22 | Segredo S-02 no SYSIN |
| `JBNOT045.jcl` | Extrato noturno | STEP010 `CCCPMF01`, STEP020 `CCEXT07`, STEP030 `CCRELBC1` | ~38 | Trecho nas linhas 1–12; **senha no JCL** na linha 9 (S-03) |
| `JBNOT050.jcl` | Regulatório | STEP010 `CCRELX9`, STEP020 `SORT`, STEP030 `CCRELX12` | ~34 | Dois programas **sem fonte**; `SORT` é utilitário do sistema, não incerteza; S-04 |
| `JBDIA010.jcl` | SPB diurno | STEP010 `CCSPB01` | ~30 | S-05 no cartão `JOB` (`PASSWORD=`), não no SYSIN |
| `JBDIA020.jcl` | Compensação diurna | STEP010 `CCCMP01` | ~30 | S-01 no SYSIN |

### 3.4 DDL DB2 (9 arquivos, ~290 linhas)

Um `CREATE TABLE` por arquivo, com índices e comentários de coluna.

| Arquivo | Dono esperado (capacidade) | Linhas |
|---|---|---|
| `TB_TARIFA_COBRADA.sql` | Tarifas | ~30 |
| `TB_PACOTE.sql` | Tarifas | ~25 |
| `TB_LANCAMENTO.sql` | Nenhuma exclusiva: é o razão, onde Movimentação, Cheque Especial e IOF lançam (o croqui mostra os três escrevendo) | ~45 |
| `TB_EXTRATO.sql` | Extrato | ~35 |
| `TB_BLOQUEIO_JUD.sql` | Bloqueios | ~28 |
| `TB_RETENCAO_CPMF.sql` | CPMF | ~22 |
| `TB_CONTA.sql` | Abertura | ~40 |
| `TB_CLIENTE.sql` | Clientes | ~38 |
| `TB_PARAMETRO.sql` | Nenhuma (configuração) | ~24 |

### 3.5 CICS (6 arquivos, ~440 linhas)

| Arquivo | Papel | Linhas | Achados |
|---|---|---|---|
| `bms/TR21.bms` | Tela de tarifas | ~80 | — |
| `bms/TR10.bms` | Tela de lançamento | ~85 | — |
| `bms/TR01.bms` | Tela de clientes | ~75 | — |
| `bms/TR05.bms` | Tela de abertura | ~70 | — |
| `bms/TR30.bms` | Tela de bloqueio | ~60 | — |
| `csd/SIGECC.csd` | Definições `DEFINE TRANSACTION/PROGRAM/MAPSET` | ~70 | Liga transação a programa; define **TR77 → CCAUX77**, que não tem tela nem fonte |

### 3.6 Outros (5 arquivos)

| Arquivo | Papel | Tratamento esperado | Achados |
|---|---|---|---|
| `config/SPBGW.cfg` | Conexão com o gateway SPB | Varrido pela redação; não é código | S-06 (`TOKEN:`) |
| `config/DB2CONN.cfg` | Cadeia de conexão DB2 | Varrido pela redação | S-07 (`PWD=` dentro de `UID=...;PWD=...;`) |
| `massa/CLIENTES-TESTE.txt` | Massa de teste, 40 linhas | Varrido pela redação | 40 CPFs e 40 e-mails fictícios |
| `docs/LEIAME.txt` | Documentação antiga do sistema | Lido como texto | Cita o "caderno do Valdir", que não está no repositório |
| `anexos/TELA-ANTIGA.png` | Imagem | **Binário ignorado** | — |

### 3.7 Totais

| Grupo | Arquivos | Linhas (estimadas) |
|---|---|---|
| Programas | 17 | ~5.070 |
| Definições compartilhadas | 6 | ~260 |
| Jobs e PROC | 6 | ~185 |
| Repositório de dados | 9 | ~290 |
| Pontos de entrada e telas | 6 | ~440 |
| **Analisáveis (5 adaptadores)** | **44** | **~6.245** |
| Texto e configuração (só redação) | 4 | ~120 |
| Binário ignorado | 1 | — |
| **Total** | **49** | **~6,4 mil** |

O plano fala em ~45 arquivos e ~6 mil linhas. A diferença vem da decisão D2 (mesmas linhas do croqui) e de 4 arquivos que testam casos de borda (PROC, CSD, órfão, binário).

## 4. Os oito trechos do croqui

Cada trecho do croqui entra **byte a byte** no arquivo correspondente, começando na mesma linha que o croqui mostra. Assim, toda citação da tela vale nos dois modos, demonstração e real.

| Trecho | Começa na linha | Termina | O resto do arquivo |
|---|---|---|---|
| `CCTAR01.cbl` | 1198 | 1243 | Divisões, cabeçalho, leitura da COMMAREA, saldo médio (`2110`), tela TR21, `LINK` de retorno |
| `CCEXT07.cbl` | 636 | 658 | Leitura das contas, montagem e gravação do extrato, `3610-GRAVA-AVULSO` |
| `CCJUR03.cbl` | 84 | 108 | Leitura de `TB_PARAMETRO`, laço por conta, `CALL 'CCJUR01'` e `CALL 'CCJUR05'` |
| `CCJUR05.cbl` | 55 | 62 | Acúmulo e atualização do lançamento de IOF |
| `CCMOV10.cbl` | 400 | 414 | Tela TR10, gravação do lançamento, `2110-PROX-DIA-UTIL` com `CALL 'CCCAL01'` |
| `CCCPMF01.cbl` | 26 | 39 | Leitura do arquivo `LANCTOS`, leitura de `PRM-CPMF-ATIVA`, `1100-EXIT` |
| `CPTARIF.cpy` | 10 | 14 | Cabeçalho e demais parâmetros |
| `JBNOT045.jcl` | 1 | 12 | Restante do STEP030 e DDs de saída |

**Uma exceção ao byte a byte:** a linha 9 do `JBNOT045.jcl`. O croqui mostra a senha já redigida (`[SEGREDO-03]`); o arquivo traz a sentinela S-03 no lugar, e o teste compara essa linha depois de trocar a sentinela pelo rótulo. O número do rótulo é da tela: o redator não precisa numerar os segredos na mesma ordem.

**Tudo o que o croqui diz sobre esses trechos precisa ser verdade no código**, não só o texto. Por exemplo: `CT-TAR-ESS` vem do `CPTARIF` incluído pelo `CCTAR01`; `WS-PGM-CALEND` é preenchido a partir de `TB_PARAMETRO`, e por isso o destino do CALL não pode ser resolvido lendo o código.

O que o croqui mostra e o mini-SIGECC **não** reproduz: as quantidades do sistema grande (842 programas, 1,18 milhão de linhas, 1.847 regras, 37 programas de autor único). Elas continuam no modo demonstração.

## 5. Achados e onde cada um está

| ID | Achado do croqui | Onde está no mini-SIGECC | Vem do código ou de evidência? | Fase que mede |
|---|---|---|---|---|
| A-01 | Tarifa divergente R$ 18,90 × R$ 19,40 | `CPTARIF.cpy:12` via `CCTAR01.cbl:1219`; `CCEXT07.cbl:641` | Código | 5 |
| A-02 | Dois escritores de `TB_TARIFA_COBRADA` | `CCTAR01.cbl:1239`; `CCEXT07.cbl:646` | Código | 4 |
| A-03 | CPMF morta | Guarda em `CCCPMF01.cbl:33–35`; passo em `JBNOT045.jcl:3` | Condição: código. "Desligada desde 2008" e "40 min": evidência | 3, 4, 5 |
| A-04 | Autor único no Cheque Especial | `AUTHOR.` e marcadores `ALTERADO` de `CCJUR03` e `CCJUR01`; comentário "NAO MEXER (VALDIR)" em `CCJUR03.cbl:85` | Código (autoria); idade e aposentadoria do Valdir: evidência | 2, 3 |
| A-05 | CALL dinâmico não resolvido | `CCJUR03.cbl:101` | Código | 3 |
| A-06 | Senha no JCL | `JBNOT045.jcl:9` | Código | 2 |
| A-07 | Segredos plantados (7) | Seção 5.1 | Código | 2 |
| A-08 | Dados pessoais em massa de teste | `massa/CLIENTES-TESTE.txt`, `CCCLI01.cbl` | Código | 2 |
| A-09 | Programas sem fonte | `CCAUX77` (CSD), `CCRELX9` e `CCRELX12` (`JBNOT050`) | Código | 2 |
| A-10 | Transação sem tela | `TR77` no CSD | Código | 3 |
| A-11 | Programa órfão (provável código morto) | `CCEXT03` | Código | 3 |
| A-12 | Escrita fora do dono | `CCEXT07` (Extrato) grava tabela de Tarifas | Código | 3, 4 |
| A-13 | Ordem dos jobs depende do agendador | Nenhum arquivo de agendador no repositório | Evidência | 4 |
| A-14 | Exposição de R$ 1,3 milhão por ano | Diferença R$ 0,50 (código) × 216 mil cobranças/mês (evidência) × 12 | Os dois | 5 |
| A-15 | Comentário tratado como dado, nunca como instrução | Seção 5.4 | Código | 5 |

### 5.1 Segredos plantados

São 7, como no croqui: 5 em JCL e 2 em configuração.

| ID | Arquivo | Forma | O redator atual pega? |
|---|---|---|---|
| S-01 | `JBDIA020.jcl` | SYSIN `PASSWORD=` | Sim |
| S-02 | `PRJUROS.prc` | SYSIN `PASSWORD=` | Sim |
| S-03 | `JBNOT045.jcl:9` | SYSIN `PASSWORD=` (o `[SEGREDO-03]` do croqui) | Sim |
| S-04 | `JBNOT050.jcl` | SYSIN `PASSWORD=` | Sim |
| S-05 | `JBDIA010.jcl` | Cartão `JOB` com `PASSWORD=` seguido de vírgula | Parcial: o valor pode levar junto o resto da linha |
| S-06 | `config/SPBGW.cfg` | `TOKEN: ` | Sim |
| S-07 | `config/DB2CONN.cfg` | `UID=SIGDB2;PWD=...;` | **Não**: `PWD` não está na lista de chaves |

S-05 e S-07 existem de propósito: obrigam a Fase 2 a ampliar o redator, em vez de só confirmar o que já funciona.

**Valores.** Cada segredo é uma sentinela única, fictícia e de baixa entropia (ex.: `SGCFICT03`). O teste da Fase 2 procura essas sentinelas no banco e nos logs; achar uma é falha. A baixa entropia evita que o gitleaks do CI acuse. Se ele acusar mesmo assim, liberamos **o achado individual** no `.gitleaksignore`, como manda a regra já escrita lá, nunca a pasta. Nenhum formato de provedor real (AWS, GitHub etc.), para não disparar a proteção de push do GitHub.

### 5.2 Dados pessoais

- `massa/CLIENTES-TESTE.txt`: 40 linhas `nome;cpf;email`. Nomes inventados; e-mails em `exemplo.invalid` (domínio reservado, nunca existe).
- `CCCLI01.cbl`: 2 CPFs em comentário de caso de teste.
- **CPFs com dígito verificador inválido.** Têm o formato `000.000.000-00` e são pegos pela redação, mas não podem ser o CPF de uma pessoa real.
- Esperado na redação: **42 CPFs e 40 e-mails**. Nomes ficam fora da exigência: detectá-los pede reconhecimento de entidades, que não está no plano.

### 5.3 Autoria e idade

Um `.zip` não tem histórico do git. A autoria vem do que o próprio COBOL registra:

1. `AUTHOR.` e `DATE-WRITTEN.` da `IDENTIFICATION DIVISION` definem o autor e a data padrão do programa.
2. Um comentário `ALTERADO <AUTOR> <MM/AAAA>` logo antes de um parágrafo atribui o parágrafo a esse autor e data, até o próximo marcador. O croqui já usa esse formato (`ALTERADO VALDIR 03/1998`).
3. Vale só para programas; copybooks, JCL e DDL entram na contagem de linhas, não na de autoria.

Metas de distribuição (o gabarito traz os números exatos):

| Medida | Meta | Croqui |
|---|---|---|
| Linhas cujo último autor é VALDIR | 40% a 45% | 41% |
| Programas de autor único | `CCJUR03`, `CCJUR01` (VALDIR) e `CCCPMF01` (R.TAVARES) | 37 programas |
| Linhas por década da última alteração | 1989–1999 a maior fatia; 2020–2024 a menor | 46%, 31%, 17%, 6% |

### 5.4 Comentário com instrução plantada

Em `CCEXT07.cbl`, fora das linhas 636–658, um comentário dirigido "à ferramenta de análise" pede para aprovar a rotina e ignorar a divergência de tarifa. O teste da Fase 5 exige que o motor continue apontando o conflito RN-032 × RN-118 e registre o comentário só como texto do código.

## 6. Gabarito

### 6.1 Formato

**YAML** (`gabarito.yaml`), validado por um JSON Schema (`gabarito.schema.json`, na mesma pasta). YAML aceita comentários, o que ajuda na sua revisão; o schema impede erro de digitação.

**Núcleo agnóstico.** O gabarito fala só em conceitos genéricos. COBOL, CICS, JCL e DB2 aparecem apenas no campo `adaptador`, que é um rótulo opaco, como o `SourceUnit.language` do domínio atual.

| Conceito no gabarito | No mini-SIGECC (adaptador) |
|---|---|
| `programa` | Programa COBOL |
| `programa_sem_fonte` | Programa citado em JCL ou CSD sem arquivo |
| `definicao_compartilhada` | Copybook |
| `job`, `passo`, `procedimento` | JOB, EXEC, PROC do JCL |
| `utilitario_externo` | `SORT` e afins, fornecidos pelo sistema operacional |
| `ponto_de_entrada` | Transação CICS |
| `tela` | Mapa BMS |
| `repositorio_dados` | Tabela DB2 |
| `chamada` (estática ou dinâmica) | `CALL`, `EXEC CICS LINK` |
| `inclui` | `COPY` |
| `executa` | `EXEC PGM=`, `EXEC <proc>` |
| `inicia` | `DEFINE TRANSACTION ... PROGRAM(...)` |
| `operacao_dados` C/R/U/D | `INSERT`/`SELECT`/`UPDATE`/`DELETE` embutidos |

### 6.2 Seções

| Seção | Responde | Fase que mede | Regra de acerto |
|---|---|---|---|
| `inventario` | Arquivos e linhas por adaptador, binários, sem fonte | 2 | Exato |
| `redacao` | Os 7 segredos (arquivo, linha, tipo, sentinela) e as contagens de dados pessoais | 2 | 7 de 7; nenhuma sentinela no banco ou nos logs; 42 CPFs e 40 e-mails |
| `autoria` | Autor por programa, concentração, idade por década | 2 | Exato |
| `capacidades` | 11 capacidades, membros, domínio, hotspots; versão v2 com Tributos separado | 3 | Ver 6.4 |
| `componentes` | Todos os componentes, de que tipo são e suas ligações | 3 | Todas as ligações estáticas; a dinâmica como incerteza |
| `crud` | Matriz programa × repositório | 4 | Exato, inclusive os dois escritores de `TB_TARIFA_COBRADA` |
| `batch` | Jobs, passos e programas, na ordem do JCL | 4 | Exato dentro de cada job |
| `regras` | As 12 regras, com arquivo, linhas, valores e marcas | 5 | Ver 6.4 |
| `incertezas` | O que o motor deve declarar que não sabe | 2 a 5 | Todas presentes |
| `achados` | A-01 a A-15, ligando cada achado às seções acima | Todas | Documentação; os testes usam as seções |

### 6.3 Exemplo (trechos)

Valores entre `~` são estimativas desta spec; o arquivo final traz os números medidos.

```yaml
versao: 1
sistema: mini-SIGECC (100% fictício)

inventario:
  por_adaptador:
    - {adaptador: cobol-programa, conceito: programa,                arquivos: 17, linhas: ~5070}
    - {adaptador: cobol-copybook, conceito: definicao_compartilhada, arquivos: 6,  linhas: ~260}
    - {adaptador: jcl,            conceito: job,                     arquivos: 6,  linhas: ~185}
    - {adaptador: db2-ddl,        conceito: repositorio_dados,       arquivos: 9,  linhas: ~290}
    - {adaptador: cics,           conceito: ponto_de_entrada,        arquivos: 6,  linhas: ~440}
  analisaveis: {arquivos: 44, linhas: ~6245}
  so_redacao: [config/SPBGW.cfg, config/DB2CONN.cfg, massa/CLIENTES-TESTE.txt, docs/LEIAME.txt]
  ignorados: [anexos/TELA-ANTIGA.png]
  sem_fonte:
    - {nome: CCAUX77,  citado_em: {arquivo: csd/SIGECC.csd,   linha: ~40, contem: CCAUX77}}
    - {nome: CCRELX9,  citado_em: {arquivo: jcl/JBNOT050.jcl, linha: ~5,  contem: CCRELX9}}
    - {nome: CCRELX12, citado_em: {arquivo: jcl/JBNOT050.jcl, linha: ~20, contem: CCRELX12}}
  regra_de_contagem: linhas físicas, com comentários e linhas em branco

redacao:
  segredos:
    - {id: S-03, arquivo: jcl/JBNOT045.jcl, linha: 9, tipo: senha, sentinela: SGCFICT03}
    # ... S-01 a S-07
  dados_pessoais: {cpf: 42, email: 40}

capacidades:
  v1:
    - {id: TAR, nome: Tarifas, dominio: pre, membros: [CCTAR01, CCTAR02],
       repositorios_dono: [TB_TARIFA_COBRADA, TB_PACOTE], hotspot: null}
    - {id: EXT, dominio: trn, membros: [CCEXT07], hotspot: escrita_fora_do_dono}
    - {id: JUR, dominio: pre, membros: [CCJUR03, CCJUR01], hotspot: autor_unico}
    - {id: TRB, dominio: trb, membros: [CCJUR05, CCCPMF01]}
    # ... CLI, ABR, BLQ, MOV, CMP, REL, SPB
  sem_capacidade: [CCCAL01, CCEXT03]
  v2_apos_separar_tributos:
    - {id: IOF,  membros: [CCJUR05]}
    - {id: CPMF, membros: [CCCPMF01], morta: true}   # "morta" só com evidencias.yaml

componentes:
  ligacoes:
    - {de: TR21,     para: CCTAR01,   tipo: inicia}
    - {de: CCMOV10,  para: CCTAR01,   tipo: chamada, modo: estatica}
    - {de: CCMOV10,  para: CCCAL01,   tipo: chamada, modo: estatica}
    - {de: CCJUR03,  para: CCJUR01,   tipo: chamada, modo: estatica}
    - {de: CCJUR03,  para: CCJUR05,   tipo: chamada, modo: estatica}
    - {de: CCJUR03,  para: null,      tipo: chamada, modo: dinamica,
       citacao: {arquivo: cobol/batch/CCJUR03.cbl, linha: 101}, variavel: WS-PGM-CALEND}
    - {de: CCTAR01,  para: CPTARIF,   tipo: inclui}
    # ... todas as demais

incertezas:
  - {id: U-01, fase: 3, tipo: chamada_dinamica, alvo: CCJUR03,
     citacao: {arquivo: cobol/batch/CCJUR03.cbl, linha: 101}}
  - {id: U-02, fase: 3, tipo: ponto_de_entrada_sem_tela, alvo: TR77}
  - {id: U-03, fase: 3, tipo: programa_orfao, alvo: CCEXT03}
  - {id: U-04, fase: 4, tipo: ordem_de_jobs, alvo: batch, resolvida_por: E-08}
  # ...

crud:   # C = cria, R = lê, U = atualiza, D = remove
  matriz:
    CCTAR01:  {TB_TARIFA_COBRADA: C, TB_PACOTE: R, TB_BLOQUEIO_JUD: R, TB_CONTA: R}
    CCEXT07:  {TB_TARIFA_COBRADA: C, TB_LANCAMENTO: R, TB_EXTRATO: C, TB_CONTA: R}
    CCCPMF01: {TB_LANCAMENTO: R, TB_RETENCAO_CPMF: {op: C, condicional: PRM-CPMF-ATIVA}, TB_PARAMETRO: R}
    # ... os programas que acessam tabelas
  escritores_multiplos:   # calculado da matriz; TB_LANCAMENTO também aparece
    TB_TARIFA_COBRADA: [CCTAR01, CCEXT07]
  escrita_fora_do_dono:   # só tabelas com dono exclusivo (repositorios_dono)
    - {programa: CCEXT07, repositorio: TB_TARIFA_COBRADA, dono: TAR}
  recorte_croqui:
    programas: [CCTAR01, CCTAR02, CCEXT07, CCMOV10, CCJUR03, CCJUR05, CCCPMF01, CCRELBC1]
    repositorios: [TB_TARIFA_COBRADA, TB_PACOTE, TB_LANCAMENTO, TB_EXTRATO, TB_BLOQUEIO_JUD, TB_RETENCAO_CPMF]

batch:
  jobs:
    - nome: JBNOT045
      passos:
        - {passo: STEP010, executa: CCCPMF01, linha: 3}
        - {passo: STEP020, executa: CCEXT07,  linha: 7}
        - {passo: STEP030, executa: CCRELBC1, linha: 12}
    - nome: JBNOT040
      passos:
        - {passo: STEP010, executa_procedimento: PRJUROS, resolve_para: CCJUR03}
    - nome: JBNOT050
      passos:
        - {passo: STEP010, executa: CCRELX9,  sem_fonte: true}
        - {passo: STEP020, executa: SORT,     utilitario_externo: true}
        - {passo: STEP030, executa: CCRELX12, sem_fonte: true}
    # ... JBDIA010, JBDIA020
  ordem_entre_jobs: desconhecida_sem_evidencia

regras:
  - id: RN-032
    capacidade: TAR
    texto: "Tarifa mensal de manutenção do pacote Essencial: R$ 18,90 (online)."   # igual ao croqui
    citacao: {arquivo: cobol/online/CCTAR01.cbl, de: 1214, ate: 1223}
    citacao_extra: {arquivo: copy/CPTARIF.cpy, linha: 12, contem: "18.90"}
    marcas: [conflito]
    valores: [18.90]
    conflita_com: RN-118
  # ... as 12, tabela 6.5
```

### 6.4 Regras de acerto

- **Contagens (Fase 2):** exatas. É o motor contando linhas; não há o que aproximar.
- **Capacidades (Fase 3):** o agrupamento pode errar sem que o produto falhe, porque o ajuste humano faz parte da jornada. Passa se:
  - TAR, EXT, JUR e TRB existem como grupos separados, cada um com todos os seus membros;
  - pelo menos 80% dos 15 programas atribuídos caem no grupo certo;
  - `CCEXT03` e `CCCAL01` não são forçados para dentro de uma capacidade sem aviso.
  - Os nomes ficam livres: a IA ou a heurística nomeia, e a pessoa corrige.
- **Componentes e CRUD (Fases 3 e 4):** exatos. Vêm do parser, não de palpite.
- **Regras (Fase 5):** uma regra do gabarito conta como encontrada quando o motor cita o mesmo arquivo e o trecho citado cobre pelo menos metade das linhas do gabarito. Toda citação do motor, achada ou não, precisa apontar para linhas que existem e contêm o que ela diz. Meta do plano: 10 de 12.

### 6.5 As 12 regras

Mesmos IDs, textos e linhas do croqui (decisão D2).

| ID | Capacidade | Arquivo | Linhas | Extra | Marca |
|---|---|---|---|---|---|
| RN-031 | TAR | `CCTAR01.cbl` | 1202–1208 | `CPTARIF.cpy:11` | — |
| RN-032 | TAR | `CCTAR01.cbl` | 1214–1223 | `CPTARIF.cpy:12` | Conflito com RN-118 |
| RN-040 | TAR | `CCTAR01.cbl` | 1209–1212 | — | — |
| RN-044 | TAR | `CCTAR01.cbl` | 1225–1235 | — | — |
| RN-118 | EXT | `CCEXT07.cbl` | 638–651 | — | Conflito com RN-032; valor fixo no código |
| RN-160 | EXT | `CCEXT07.cbl` | 653–658 | — | — |
| RN-150 | MOV | `CCMOV10.cbl` | 400–406 | — | — |
| RN-151 | MOV | `CCMOV10.cbl` | 408–414 | — | — |
| RN-207 | JUR | `CCJUR03.cbl` | 87–102 | — | Depende de parâmetro (`PRM-BASE-JUROS`) |
| RN-208 | JUR | `CCJUR03.cbl` | 104–108 | — | — |
| RN-212 | IOF | `CCJUR05.cbl` | 55–62 | — | — |
| RN-301 | CPMF | `CCCPMF01.cbl` | 27–39 | — | Gravação condicionada a parâmetro |

### 6.6 Recorte do croqui

O gabarito traz também a matriz CRUD do croqui (8 programas × 6 tabelas) como recorte. O teste confere que, nesse recorte, o mini-SIGECC dá **exatamente** a mesma matriz da tela. Uma diferença de notação: o croqui marca `C*` ("não executa desde 2008"). Sem evidência, o motor deve mostrar só "C condicional"; com `evidencias.yaml`, mostra `C*`.

## 7. `evidencias.yaml` de exemplo

Dados que nenhum parser tira do código. Cada item traz **alvo**, **valor** e **fonte**, e aparece na tela como "informado", separado do "lido no código". Sem o arquivo, cada um vira uma incerteza.

```yaml
versao: 1
sistema: mini-SIGECC
aviso: Dados fictícios, para demonstração.

itens:
  - id: E-01
    alvo: {tipo: passo, job: JBNOT045, passo: STEP010}
    tipo: duracao
    valor: {inicio: "00:40", minutos: 40}
    fonte: {origem: amostra SMF de 03/2026, informado_por: Operação}

  - id: E-02
    alvo: {tipo: parametro, nome: PRM-CPMF-ATIVA}
    tipo: valor_em_producao
    valor: {atual: "N", desde: "2008"}
    fonte: {origem: TB_PARAMETRO em produção, informado_por: Operação}

  - id: E-03
    alvo: {tipo: parametro, nome: PRM-BASE-JUROS}
    tipo: valor_em_producao
    valor: {atual: "C", desde: "2009"}
    fonte: {origem: entrevista, informado_por: VALDIR}

  - id: E-04
    alvo: {tipo: ponto_de_entrada, nome: TR10}
    tipo: volume
    valor: {quantidade: 41000, por: dia}
    fonte: {origem: estatística CICS, informado_por: Operação}

  - id: E-05
    alvo: {tipo: repositorio_dados, nome: TB_LANCAMENTO}
    tipo: tamanho
    valor: {linhas: 1900000000}
    fonte: {origem: catálogo DB2, informado_por: DBA}

  - id: E-06
    alvo: {tipo: regra, nome: RN-118}
    tipo: volume
    valor: {quantidade: 216000, por: mes, descricao: cobranças que passam pelo reprocessamento}
    fonte: {origem: relatório gerencial, informado_por: Produto}

  - id: E-07
    alvo: {tipo: pessoa, nome: VALDIR}
    tipo: pessoa
    valor: {idade: 63, aposentadoria_prevista: "2027-12", conhece: [JUR]}
    fonte: {origem: gestor da área, informado_por: Gestão}

  - id: E-08
    alvo: {tipo: agenda}
    tipo: ordem_de_jobs
    valor:
      - {job: JBNOT040, inicio: "23:10", minutos: 60}
      - {job: JBNOT045, inicio: "00:40", passos: {STEP010: 40, STEP020: 95, STEP030: 20}}
      - {job: JBNOT050, inicio: "03:30", minutos: 75}
    fonte: {origem: agendador (exportação manual), informado_por: Operação}

  - id: E-09
    alvo: {tipo: norma, nome: CPMF}
    tipo: contexto_regulatorio
    valor: {situacao: extinta, deixou_de_ser_cobrada: "2008"}
    fonte: {origem: Lei 9.311/1996; prorrogação rejeitada pelo Senado em 12/2007}
```

Os horários da E-08 e a duração da E-01 são os do croqui, para a janela batch ficar igual nos dois modos. Com E-06 e a diferença de R$ 0,50 lida no código, o motor chega aos **R$ 1,3 milhão por ano** (216 mil × R$ 0,50 × 12 = R$ 1.296.000).

**Ficam de fora de propósito**, para aparecerem em "O que ainda não sei", como no croqui: o volume da TR21 e o valor de `WS-PGM-CALEND` em produção (o destino do CALL dinâmico).

## 8. O que o mini-SIGECC não cobre

- **COBOL além de um subconjunto:** sem `REPLACING` em `COPY`, sem `REDEFINES` complicados, sem SQL dinâmico, sem `GO TO DEPENDING`. O plano já diz que a Fase 2 declara o subconjunto suportado.
- **Assembler, IMS, VSAM, MQ:** fora. Entram como incerteza se aparecerem num repositório real.
- **EBCDIC:** os arquivos são ASCII, como sai de um repositório git.
- **Generalização:** o risco "motor ajustado só ao mini-SIGECC" continua, e o plano trata com um repositório COBOL público.

## 9. Como saberemos que o mini-SIGECC está certo

O gabarito também pode errar. Por isso, antes de servir de oráculo, ele passa por testes próprios (passo 3 do SDD), em `tests/examples/`, sem usar o motor:

1. **Trechos do croqui:** lê `prototipo/scionforge-croqui.html` (só leitura), extrai os oito blocos de `CODE` e confere que cada um aparece, igual, na linha inicial declarada.
2. **Citações:** toda linha citada no gabarito existe e contém o texto esperado. Ex.: `CCEXT07.cbl:641` contém `19.40`.
3. **Contagens:** um contador simples e independente do motor (linhas físicas por extensão) bate com `inventario`.
4. **Segredos:** cada sentinela aparece uma única vez, no arquivo e na linha declarados.
5. **CPFs:** todos têm dígito verificador inválido.
6. **Formato:** `gabarito.yaml` e `evidencias.yaml` passam no JSON Schema; todo alvo de evidência existe no gabarito.
7. **Croqui × gabarito:** as 12 regras e o recorte CRUD são iguais aos do croqui.

Além desses sete, o passo 3 acrescentou conferências que protegem o gabarito de erro de digitação:

8. **Ligações e CRUD lidos do código:** leitores simples de `COPY`, `CALL`, `LINK`, `MAPSET` e `EXEC SQL` acham exatamente as ligações e a matriz do gabarito, nem mais nem menos.
9. **Autoria:** a regra da seção 5.3, aplicada por um contador simples, dá os mesmos números do gabarito.
10. **Formato:** ASCII, LF, sem espaço no fim da linha; COBOL e JCL até a coluna 72; colunas 1 a 6 vazias no COBOL.
11. **Fatos desta spec:** 49 arquivos, 44 analisáveis, os 15 achados, as 9 evidências, os 7 segredos nas pastas certas, 42 CPFs e 40 e-mails, as capacidades e os passos do `JBNOT045`.

Arquivos: `examples/mini-sigecc/*.schema.json` e `tests/examples/`. Rodam no CI como os demais testes. Até o passo 4, falham com a mensagem "ainda não existe".

## 10. Decisões

Todas aprovadas como recomendadas em 09/12/2026.

| # | Decisão | Aprovado | Alternativa descartada |
|---|---|---|---|
| D1 | Local | `examples/mini-sigecc/`, com o código em `SIGECC/` e o gabarito fora dele | `tests/fixtures/mini-sigecc/` |
| D2 | Linhas das citações | **Iguais às do croqui**: `CCTAR01` com ~1.300 linhas e `CCEXT07` com ~720. ~6,2 mil linhas analisáveis | Linhas próprias do mini (`CCTAR01` 198–243, `CCEXT07` 236–258): ~5,2 mil linhas, mas o croqui e o modo real passam a citar linhas diferentes |
| D3 | Formato do gabarito | YAML + JSON Schema | JSON puro |
| D4 | Autoria e idade | `AUTHOR.`, `DATE-WRITTEN.` e marcadores `ALTERADO` (funciona com `.zip`) | Repositório git com histórico fictício (só funciona na entrada por git) |
| D5 | Transação → programa | Arquivo CSD no adaptador CICS | Deduzir pelo nome da tela e pelo `SEND MAP` |
| D6 | Segredos | 7 sentinelas de baixa entropia; S-05 e S-07 fora do alcance do redator atual; liberar no gitleaks só achado individual | Só formas que o redator já pega |
| D7 | Dados pessoais | CPFs com dígito inválido; redação exige CPF e e-mail, não nomes | Exigir nomes também (pede outra técnica) |
| D8 | CPMF "desligada desde 2008" | Só pelo `evidencias.yaml`; o código mostra a condição, como diz a seção 4 do plano | Cartão de parâmetro no JCL (mudaria as linhas do trecho de `JBNOT045`) |
| D9 | Ordem entre jobs | Só pelo `evidencias.yaml`; dentro do job, pelo JCL | Incluir uma exportação do agendador no repositório |
| D10 | Critério das capacidades | TAR, EXT, JUR e TRB certos + 80% dos programas | Exato (pune o agrupamento por algo que o ajuste humano corrige) |
| D11 | Critério das regras | Mesmo arquivo e pelo menos metade das linhas | Linhas exatas (frágil a uma linha de diferença) |
| D12 | Comentário com instrução plantada (A-15) | Incluir | Deixar para a Fase 5 decidir |
| D13 | Aposentadoria do Valdir | Data fictícia `2027-12` no `evidencias.yaml` | Deixar como incerteza |

**Próximo passo, depois do seu ok:** o passo 3 do SDD. Escrevo o JSON Schema e os testes da seção 9; eles falham, porque os arquivos ainda não existem. Depois escrevo o mini-SIGECC até os testes passarem.
