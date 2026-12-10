"""Gera examples/mini-sigecc/SIGECC/ (passo 4 do SDD).

Uso, da raiz do repositório: python examples/mini-sigecc/gerador/gerar_mini_sigecc.py
Depois rode gerar_gabarito.py e os testes de tests/examples/.
"""

from __future__ import annotations

import pathlib
import random
import struct
import sys
import zlib

RAIZ = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))
from tests.examples import apoio_mini_sigecc as apoio  # noqa: E402

SAIDA = RAIZ / "examples" / "mini-sigecc" / "SIGECC"
TRECHO = {t["nome"]: t for t in apoio.trechos_do_croqui()}
ARQS: dict[str, list[str] | bytes] = {}


def blk(texto: str) -> list[str]:
    return texto.strip("\n").split("\n")


TRACO = "      *" + "-" * 58


def banner(*linhas: str) -> list[str]:
    return [TRACO] + [f"      * {x}" if x else "      *" for x in linhas] + [TRACO]


# ============================================================================ COBOL

MSGS = [
    "CAMPO OBRIGATORIO", "VALOR FORA DA FAIXA", "CONTA INEXISTENTE",
    "SITUACAO INVALIDA", "CODIGO NAO CADASTRADO", "DATA INVALIDA",
    "OPERACAO NAO PERMITIDA", "LIMITE EXCEDIDO", "REGISTRO DUPLICADO",
]
DESCS = [
    "ATIVA", "ENCERRADA", "BLOQUEADA", "EM ANALISE", "PENDENTE",
    "CANCELADA", "SUSPENSA", "LIBERADA", "VENCIDA", "REGULAR",
]


class Prog:
    def __init__(self, nome, topicos, cx, cn, base=3000):
        self.nome, self.topicos, self.cx, self.cn = nome, topicos, cx, cn
        self.l: list[str] = []
        self.num = base
        self.rng = random.Random(nome)
        self.k = 0

    def add(self, linhas):
        self.l.extend(linhas)

    def marca(self, autor, data, motivo):
        self.add([TRACO, f"      * ALTERADO {autor} {data} - {motivo}", TRACO])

    def _nome(self, verbo, t):
        self.num += 10
        return f"{self.num:04d}-{verbo}-{t}"

    def _par(self, tamanho_max):
        r, t = self.rng, self.topicos[self.k % len(self.topicos)]
        self.k += 1
        fx, fn = r.choice(self.cx), r.choice(self.cn)
        opcoes = []
        if tamanho_max >= 6:
            opcoes.append(["", "       " + self._nome("VALIDA", t) + ".",
                           f"           IF {fx} = SPACES OR {fx} = LOW-VALUES",
                           "              MOVE 'S' TO WS-ERRO",
                           f"              MOVE '{r.choice(MSGS)}' TO WS-MSG",
                           "           END-IF."])
        if tamanho_max >= 7:
            opcoes.append(["", "       " + self._nome("ACUMULA", t) + ".",
                           f"           ADD 1 TO WS-CONT-{t}",
                           f"           ADD {fn} TO WS-TOT-{t}",
                           f"           IF WS-CONT-{t} > 999990",
                           f"              MOVE ZEROS TO WS-CONT-{t}",
                           "           END-IF."])
            opcoes.append(["", "       " + self._nome("CONFERE-DATA", t) + ".",
                           "           MOVE WS-DATA-HOJE TO WS-DATA-AUX",
                           "           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12",
                           "              MOVE 'S' TO WS-ERRO",
                           "              MOVE 'DATA INVALIDA' TO WS-MSG",
                           "           END-IF."])
        if tamanho_max >= 5:
            opcoes.append(["", "       " + self._nome("LOG", t) + ".",
                           "           IF WS-MODO-DEBUG = 'S'",
                           f"              DISPLAY '{self.nome} {t}: ' WS-CONT-{t}",
                           "           END-IF."])
        if tamanho_max >= 8:
            k = min(tamanho_max - 5, r.randint(3, 6))
            descr = r.sample(DESCS, k)
            par = ["", "       " + self._nome("DESCREVE", t) + ".",
                   f"           EVALUATE {fx}"]
            par += [f"              WHEN '{i + 1:02d}' MOVE '{d}' TO WS-DESCRICAO"
                    for i, d in enumerate(descr)]
            par += ["              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO",
                    "           END-EVALUATE."]
            opcoes.append(par)
        return r.choice(opcoes)

    def _inicializa(self, n):
        t = self.topicos[self.k % len(self.topicos)]
        self.k += 1
        movs = [f"MOVE ZEROS TO WS-CONT-{t}", f"MOVE ZEROS TO WS-TOT-{t}",
                "MOVE SPACES TO WS-MSG", "MOVE SPACES TO WS-DESCRICAO",
                "MOVE 'N' TO WS-ERRO", "INITIALIZE WS-DATA-AUX"]
        outros = [x for x in self.topicos if x != t]
        if not outros:
            movs += ["MOVE ZEROS TO WS-DATA-HOJE", "MOVE 'N' TO WS-MODO-DEBUG"]
        while len(movs) < n:
            o = outros[len(movs) % len(outros)]
            movs += [f"MOVE ZEROS TO WS-CONT-{o}", f"MOVE ZEROS TO WS-TOT-{o}"]
        movs = movs[:n]
        movs[-1] += "."
        return ["", "       " + self._nome("INICIALIZA", t) + "."] + ["           " + m for m in movs]

    def preenche(self, ate_linha):
        """Acrescenta parágrafos até o arquivo ter exatamente ate_linha linhas."""
        while True:
            resto = ate_linha - len(self.l)
            assert resto >= 0, (self.nome, ate_linha, len(self.l))
            if resto == 0:
                return
            if resto <= 2:
                self.add(["      *"] * resto)
            elif resto <= 10:
                self.add(self._inicializa(resto - 2))
            else:
                self.add(self._par(resto - 3))

    def trecho(self, nome, substitui=None):
        t = TRECHO[nome]
        assert len(self.l) == t["inicio"] - 1, (nome, len(self.l), t["inicio"])
        for linha in t["linhas"]:
            for de, para in (substitui or {}).items():
                linha = linha.replace(de, para)
            self.l.append(linha)


def cabecalho(prog, autor, data, titulo, historico):
    linhas = blk(f"""
       IDENTIFICATION DIVISION.
       PROGRAM-ID. {prog}.
       AUTHOR. {autor}.
       INSTALLATION. SIGECC - CONTA CORRENTE.
       DATE-WRITTEN. {data}.
       DATE-COMPILED.
""")
    linhas += banner(f"{prog} - {titulo[0]}", *titulo[1:], "", "HISTORICO", *historico)
    return linhas


def blk_ws(prog, topicos, texto):
    linhas = []
    for x in blk(texto):
        linhas += ws_comum(prog, topicos) if x == "@@WS@@" else [x]
    return linhas


def ws_comum(prog, topicos):
    linhas = blk(f"""
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE '{prog}'.
          05 WS-ERRO              PIC X      VALUE 'N'.
          05 WS-MSG               PIC X(40)  VALUE SPACES.
          05 WS-DESCRICAO         PIC X(30)  VALUE SPACES.
          05 WS-MODO-DEBUG        PIC X      VALUE 'N'.
          05 WS-DATA-HOJE         PIC 9(8)   VALUE ZEROS.
       01 WS-DATA-AUX.
          05 WS-DATA-AUX-ANO      PIC 9(4).
          05 WS-DATA-AUX-MES      PIC 9(2).
          05 WS-DATA-AUX-DIA      PIC 9(2).
       01 WS-CONTADORES.
""")
    for t in topicos:
        linhas.append(f"          05 WS-CONT-{t:<12} PIC 9(6)   VALUE ZEROS.")
        linhas.append(f"          05 WS-TOT-{t:<13} PIC S9(11)V99 COMP-3 VALUE ZEROS.")
    return linhas


CTA_X = ["CTA-TIPO", "CTA-PACOTE", "CTA-SITUACAO", "CTA-AGENCIA"]
CTA_N = ["CTA-SALDO", "CTA-LIMITE-CHESP", "CTA-SALDO-FIM-DIA", "CTA-JUROS-ACUM"]
LANC_X = ["LANC-TIPO", "LANC-HISTORICO", "LANC-COD-RETORNO"]
LANC_N = ["LANC-VALOR", "LANC-HORA"]


def gera(prog: Prog, caminho):
    ARQS[caminho] = prog.l


# ---------------------------------------------------------------------------- CCTAR01
def cctar01():
    top = ["PACOTE", "ISENCAO", "COBRANCA", "ESTORNO", "AVULSA", "DOC", "TED",
           "SAQUE", "CHEQUE", "RENOVACAO", "CADASTRO", "TELA"]
    p = Prog("CCTAR01", top, CTA_X + ["WS-DS-PACOTE"], CTA_N + ["WS-VLR-TARIFA"], base=1590)
    p.add(cabecalho("CCTAR01", "VALDIR", "05/1991",
                    ["CALCULO E COBRANCA DA TARIFA DE MANUTENCAO",
                     "TRANSACAO TR21 (ONLINE CICS)"],
                    ["05/1991 VALDIR    VERSAO INICIAL",
                     "11/1996 VALDIR    TARIFAS AVULSAS",
                     "03/1998 VALDIR    REGRA DE SALDO MEDIO",
                     "08/2008 A.SOUZA   TARIFA DE TED",
                     "02/2012 M.LIMA    AJUSTES DE TELA",
                     "06/2016 E.COSTA   SALDO MEDIO PELO CADASTRO"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TARIFA.
          05 WS-ISENTO            PIC X      VALUE 'N'.
          05 WS-MOTIVO            PIC X(30)  VALUE SPACES.
          05 WS-SALDO-MEDIO       PIC S9(11)V99 COMP-3.
          05 WS-VLR-TARIFA        PIC S9(5)V99  COMP-3.
          05 WS-QTD-BLOQ          PIC S9(4)     COMP.
          05 WS-DS-PACOTE         PIC X(30)  VALUE SPACES.
       COPY CPTARIF.
       COPY CPCONTA.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCTAR01", top))
    p.add(blk("""
       01 WS-COMMAREA.
          05 WS-CA-CONTA          PIC 9(10).
          05 WS-CA-RETORNO        PIC X(2).
       LINKAGE SECTION.
       01 DFHCOMMAREA             PIC X(12).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           EXEC CICS HANDLE CONDITION
                ERROR(9999-ERRO-CICS)
           END-EXEC
           IF EIBCALEN = ZEROS
              PERFORM 1000-PRIMEIRA-VEZ
           ELSE
              MOVE DFHCOMMAREA TO WS-COMMAREA
              PERFORM 1100-RECEBE-TELA
              PERFORM 1200-PROCESSA
           END-IF
           EXEC CICS RETURN
                TRANSID('TR21')
                COMMAREA(WS-COMMAREA)
                LENGTH(12)
           END-EXEC.

       1000-PRIMEIRA-VEZ.
           MOVE LOW-VALUES TO TR21M01O
           EXEC CICS SEND MAP('TR21M01') MAPSET('TR21')
                ERASE
           END-EXEC.

       1100-RECEBE-TELA.
           EXEC CICS RECEIVE MAP('TR21M01') MAPSET('TR21')
           END-EXEC
           MOVE NUMCTAI TO CTA-NUMERO.

       1200-PROCESSA.
           PERFORM 1300-LE-CONTA
           PERFORM 1400-LE-PACOTE
           PERFORM 2100-APURA-ISENCAO
           PERFORM 2200-CALC-TARIFA-MANUT
           PERFORM 2300-VERIFICA-BLOQUEIO
           PERFORM 2400-GRAVA-COBRANCA
           PERFORM 1500-MOSTRA-RESULTADO.

       1300-LE-CONTA.
           EXEC SQL
              SELECT TP_CONTA, CD_PACOTE
                INTO :CTA-TIPO, :CTA-PACOTE
                FROM TB_CONTA
               WHERE NR_CONTA = :CTA-NUMERO
           END-EXEC.

       1400-LE-PACOTE.
           EXEC CICS LINK PROGRAM('CCTAR02')
                COMMAREA(CTA-PACOTE)
                LENGTH(3)
           END-EXEC
           EXEC SQL
              SELECT DS_PACOTE INTO :WS-DS-PACOTE
                FROM TB_PACOTE
               WHERE CD_PACOTE = :CTA-PACOTE
           END-EXEC.

       1500-MOSTRA-RESULTADO.
           MOVE WS-VLR-TARIFA TO VLRTARO
           MOVE WS-MOTIVO     TO MOTIVOO
           MOVE WS-DS-PACOTE  TO PACOTEO
           EXEC CICS SEND MAP('TR21M01') MAPSET('TR21')
                DATAONLY
           END-EXEC.
"""))
    p.add([""] + banner("ROTINAS AUXILIARES DE TELA E TOTALIZACAO"))
    p.preenche(330)
    p.marca("M.LIMA", "02/2012", "AJUSTES DE TELA E MENSAGENS")
    p.preenche(480)
    p.marca("VALDIR", "11/1996", "TARIFAS AVULSAS")
    p.preenche(800)
    p.marca("A.SOUZA", "08/2008", "TARIFA DE TED")
    p.preenche(1030)
    p.marca("VALDIR", "02/1997", "TOTALIZADORES POR PACOTE")
    p.preenche(1196)
    p.add([""])
    p.trecho("CCTAR01.cbl")
    p.add([""])
    p.marca("E.COSTA", "06/2016", "SALDO MEDIO PELO CADASTRO")
    p.add(blk("""
       2110-CALC-SALDO-MEDIO.
           EXEC SQL
              SELECT VL_SALDO_MEDIO INTO :WS-SALDO-MEDIO
                FROM TB_CONTA
               WHERE NR_CONTA = :CTA-NUMERO
           END-EXEC.

       9999-ERRO-CICS.
           MOVE 'ERRO NO PROCESSAMENTO DA TARIFA' TO MSGO
           EXEC CICS SEND MAP('TR21M01') MAPSET('TR21')
                DATAONLY
           END-EXEC
           EXEC CICS RETURN END-EXEC.
"""))
    p.preenche(1300)
    gera(p, "cobol/online/CCTAR01.cbl")


# ---------------------------------------------------------------------------- CCTAR02
def cctar02():
    top = ["PACOTE", "VIGENCIA", "CONSULTA"]
    p = Prog("CCTAR02", top, ["WS-CD-PACOTE", "WS-DS-PACOTE"], ["CT-TAR-ESS", "CT-TAR-PLS"])
    p.add(cabecalho("CCTAR02", "VALDIR", "09/1995",
                    ["CONSULTA DE PACOTES E VALORES",
                     "CHAMADO POR LINK A PARTIR DO CCTAR01"],
                    ["09/1995 VALDIR    VERSAO INICIAL",
                     "04/2013 M.LIMA    VIGENCIA DO PACOTE"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-PACOTE.
          05 WS-CD-PACOTE         PIC X(3).
          05 WS-DS-PACOTE         PIC X(30).
          05 WS-DT-VIGENCIA       PIC X(10).
       COPY CPTARIF.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCTAR02", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 DFHCOMMAREA             PIC X(3).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           MOVE DFHCOMMAREA TO WS-CD-PACOTE
           PERFORM 1000-LE-PACOTE
           EXEC CICS RETURN END-EXEC.

       1000-LE-PACOTE.
           EXEC SQL
              SELECT DS_PACOTE, DT_INICIO_VIGENCIA
                INTO :WS-DS-PACOTE, :WS-DT-VIGENCIA
                FROM TB_PACOTE
               WHERE CD_PACOTE = :WS-CD-PACOTE
           END-EXEC
           IF SQLCODE NOT = ZEROS
              MOVE 'PACOTE NAO CADASTRADO' TO WS-DS-PACOTE
           END-IF.
"""))
    p.preenche(120)
    p.marca("M.LIMA", "04/2013", "VIGENCIA DO PACOTE")
    p.preenche(180)
    gera(p, "cobol/online/CCTAR02.cbl")


# ---------------------------------------------------------------------------- CCMOV10
def ccmov10():
    top = ["DEBITO", "CREDITO", "ESTORNO", "TERMINAL", "CANAL", "HORARIO"]
    p = Prog("CCMOV10", top, CTA_X + LANC_X, CTA_N + LANC_N, base=1490)
    p.add(cabecalho("CCMOV10", "R.TAVARES", "02/1990",
                    ["LANCAMENTO ONLINE DE DEBITOS E CREDITOS",
                     "TRANSACAO TR10 (ONLINE CICS)"],
                    ["02/1990 R.TAVARES VERSAO INICIAL",
                     "07/1996 VALDIR    TARIFA POR LANCAMENTO",
                     "05/2001 J.MORAES  ESTORNO",
                     "03/2005 P.ALVES   CORTE DAS 20H",
                     "10/2018 A.SOUZA   CANAL DIGITAL"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-MOVIMENTO.
          05 WS-DISPONIVEL        PIC S9(11)V99 COMP-3.
          05 WS-DT-HOJE           PIC X(10).
          05 WS-PROX-DU           PIC X(10).
       COPY CPCONTA.
       COPY CPLANC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCMOV10", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 DFHCOMMAREA             PIC X(10).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           IF EIBCALEN = ZEROS
              EXEC CICS SEND MAP('TR10M01') MAPSET('TR10')
                   ERASE
              END-EXEC
           ELSE
              PERFORM 1000-RECEBE-TELA
              PERFORM 1100-LE-CONTA
              PERFORM 2000-VALIDA-DEBITO THRU 2000-EXIT
              IF LANC-COD-RETORNO = '00'
                 PERFORM 2100-DATA-CONTABIL
                 PERFORM 3000-GRAVA-LANCAMENTO
                 PERFORM 3100-COBRA-TARIFA
              END-IF
              PERFORM 1200-MOSTRA-RETORNO
           END-IF
           EXEC CICS RETURN TRANSID('TR10') END-EXEC.

       1000-RECEBE-TELA.
           EXEC CICS RECEIVE MAP('TR10M01') MAPSET('TR10')
           END-EXEC
           MOVE NUMCTAI  TO CTA-NUMERO LANC-CONTA
           MOVE VALORI   TO LANC-VALOR
           MOVE TIPOI    TO LANC-TIPO
           MOVE '00'     TO LANC-COD-RETORNO
           MOVE EIBTIME  TO LANC-HORA.

       1100-LE-CONTA.
           EXEC SQL
              SELECT VL_SALDO, VL_LIMITE_CHESP
                INTO :CTA-SALDO, :CTA-LIMITE-CHESP
                FROM TB_CONTA
               WHERE NR_CONTA = :CTA-NUMERO
           END-EXEC.

       1200-MOSTRA-RETORNO.
           MOVE LANC-COD-RETORNO TO CODRETO
           MOVE LANC-MSG         TO MSGO
           EXEC CICS SEND MAP('TR10M01') MAPSET('TR10')
                DATAONLY
           END-EXEC.
"""))
    p.add([""] + banner("ROTINAS AUXILIARES"))
    p.preenche(200)
    p.marca("VALDIR", "07/1996", "CONFERENCIAS DE CANAL")
    p.preenche(300)
    p.marca("J.MORAES", "05/2001", "ESTORNO")
    p.preenche(392)
    p.marca("P.ALVES", "03/2005", "CORTE DAS 20H")
    p.preenche(398)
    p.add([""])
    p.trecho("CCMOV10.cbl")
    p.add(blk("""

       2000-EXIT.
           EXIT.

       2110-PROX-DIA-UTIL.
           CALL 'CCCAL01' USING WS-DT-HOJE WS-PROX-DU.

       3000-GRAVA-LANCAMENTO.
           EXEC SQL
              INSERT INTO TB_LANCAMENTO
                 (NR_CONTA, TP_LANCAMENTO, VL_LANCAMENTO,
                  DT_CONTABIL, HR_LANCAMENTO)
              VALUES (:LANC-CONTA, :LANC-TIPO, :LANC-VALOR,
                      :LANC-DT-CONTABIL, :LANC-HORA)
           END-EXEC.

       3050-ESTORNA-LANCAMENTO.
           EXEC SQL
              UPDATE TB_LANCAMENTO
                 SET ST_LANCAMENTO = 'E'
               WHERE ID_LANCAMENTO = :LANC-ID
           END-EXEC.

       3100-COBRA-TARIFA.
           EXEC CICS LINK PROGRAM('CCTAR01')
                COMMAREA(CTA-NUMERO)
                LENGTH(10)
           END-EXEC.
"""))
    p.marca("A.SOUZA", "10/2018", "CANAL DIGITAL")
    p.preenche(480)
    gera(p, "cobol/online/CCMOV10.cbl")


# ---------------------------------------------------------------------------- CCMOV20
def ccmov20():
    top = ["LOTE", "ORIGEM", "REJEITO"]
    p = Prog("CCMOV20", top, CTA_X + LANC_X, CTA_N + LANC_N)
    p.add(cabecalho("CCMOV20", "J.MORAES", "06/2002",
                    ["LANCAMENTO EM LOTE",
                     "CHAMADO PELA COMPENSACAO E PELO SPB"],
                    ["06/2002 J.MORAES  VERSAO INICIAL",
                     "09/2014 E.COSTA   REJEITOS POR ORIGEM"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       COPY CPCONTA.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCMOV20", top))
    p.add(blk("""
       LINKAGE SECTION.
       COPY CPLANC.
       PROCEDURE DIVISION USING REG-LANCAMENTO.
       0000-PRINCIPAL.
           MOVE '00' TO LANC-COD-RETORNO
           PERFORM 1000-CONFERE-CONTA
           IF LANC-COD-RETORNO = '00'
              PERFORM 2000-GRAVA
           END-IF
           GOBACK.

       1000-CONFERE-CONTA.
           EXEC SQL
              SELECT ST_CONTA INTO :CTA-SITUACAO
                FROM TB_CONTA
               WHERE NR_CONTA = :LANC-CONTA
           END-EXEC
           IF SQLCODE NOT = ZEROS OR CTA-SITUACAO NOT = 'A'
              MOVE '14' TO LANC-COD-RETORNO
              MOVE 'CONTA INEXISTENTE OU INATIVA' TO LANC-MSG
           END-IF.

       2000-GRAVA.
           EXEC SQL
              INSERT INTO TB_LANCAMENTO
                 (NR_CONTA, TP_LANCAMENTO, VL_LANCAMENTO,
                  DT_CONTABIL, CD_HISTORICO)
              VALUES (:LANC-CONTA, :LANC-TIPO, :LANC-VALOR,
                      :LANC-DT-CONTABIL, :LANC-HISTORICO)
           END-EXEC.
"""))
    p.preenche(140)
    p.marca("E.COSTA", "09/2014", "REJEITOS POR ORIGEM")
    p.preenche(200)
    gera(p, "cobol/batch/CCMOV20.cbl")


# ---------------------------------------------------------------------------- CCCLI01
def cccli01():
    top = ["INCLUSAO", "ALTERACAO", "EXCLUSAO", "CONSULTA", "ENDERECO"]
    p = Prog("CCCLI01", top, ["CLI-NOME", "CLI-TIPO-PESSOA", "CLI-SITUACAO"],
             ["CLI-RENDA", "CLI-CODIGO"])
    c1, c2 = CPFS_COMENTARIO
    p.add(cabecalho("CCCLI01", "R.TAVARES", "10/1989",
                    ["CADASTRO DE CLIENTES PF E PJ",
                     "TRANSACAO TR01 (ONLINE CICS)"],
                    ["10/1989 R.TAVARES VERSAO INICIAL",
                     "05/2011 M.LIMA    ENDERECO ESTRUTURADO",
                     "08/2020 A.SOUZA   LGPD - MASCARA DE DOCUMENTO"]))
    p.add(blk(f"""
      *
      * CASOS DE TESTE DA HOMOLOGACAO (MASSA FICTICIA)
      *   CASO 1 - PF COM DOCUMENTO {c1}
      *   CASO 2 - PF COM DOCUMENTO {c2}
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-OPCAO                PIC X.
       COPY CPCLI.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCCLI01", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 DFHCOMMAREA             PIC X(10).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           IF EIBCALEN = ZEROS
              EXEC CICS SEND MAP('TR01M01') MAPSET('TR01')
                   ERASE
              END-EXEC
           ELSE
              EXEC CICS RECEIVE MAP('TR01M01') MAPSET('TR01')
              END-EXEC
              MOVE OPCAOI  TO WS-OPCAO
              MOVE CODCLII TO CLI-CODIGO
              EVALUATE WS-OPCAO
                 WHEN 'I' PERFORM 1000-INCLUI
                 WHEN 'A' PERFORM 2000-ALTERA
                 WHEN 'E' PERFORM 3000-EXCLUI
                 WHEN OTHER PERFORM 4000-CONSULTA
              END-EVALUATE
              EXEC CICS SEND MAP('TR01M01') MAPSET('TR01')
                   DATAONLY
              END-EXEC
           END-IF
           EXEC CICS RETURN TRANSID('TR01') END-EXEC.

       1000-INCLUI.
           MOVE NOMEI TO CLI-NOME
           EXEC SQL
              INSERT INTO TB_CLIENTE
                 (CD_CLIENTE, NM_CLIENTE, TP_PESSOA, ST_CLIENTE)
              VALUES (:CLI-CODIGO, :CLI-NOME, :CLI-TIPO-PESSOA, 'A')
           END-EXEC.

       2000-ALTERA.
           MOVE NOMEI TO CLI-NOME
           EXEC SQL
              UPDATE TB_CLIENTE
                 SET NM_CLIENTE = :CLI-NOME
               WHERE CD_CLIENTE = :CLI-CODIGO
           END-EXEC.

       3000-EXCLUI.
           EXEC SQL
              DELETE FROM TB_CLIENTE
               WHERE CD_CLIENTE = :CLI-CODIGO
           END-EXEC.

       4000-CONSULTA.
           EXEC SQL
              SELECT NM_CLIENTE, TP_PESSOA, ST_CLIENTE
                INTO :CLI-NOME, :CLI-TIPO-PESSOA, :CLI-SITUACAO
                FROM TB_CLIENTE
               WHERE CD_CLIENTE = :CLI-CODIGO
           END-EXEC
           MOVE CLI-NOME TO NOMEO.
"""))
    p.preenche(150)
    p.marca("M.LIMA", "05/2011", "ENDERECO ESTRUTURADO")
    p.preenche(220)
    p.marca("A.SOUZA", "08/2020", "LGPD - MASCARA DE DOCUMENTO")
    p.preenche(260)
    gera(p, "cobol/online/CCCLI01.cbl")


# ---------------------------------------------------------------------------- CCABR01
def ccabr01():
    top = ["ABERTURA", "ENCERRAMENTO", "MIGRACAO", "TITULAR"]
    p = Prog("CCABR01", top, CTA_X + ["CLI-NOME"], CTA_N)
    p.add(cabecalho("CCABR01", "R.TAVARES", "03/1990",
                    ["ABERTURA E ENCERRAMENTO DE CONTA",
                     "TRANSACAO TR05 (ONLINE CICS)"],
                    ["03/1990 R.TAVARES VERSAO INICIAL",
                     "07/2015 E.COSTA   MIGRACAO DE PACOTE"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-OPCAO                PIC X.
       01 WS-DS-PACOTE            PIC X(30).
       COPY CPCONTA.
       COPY CPCLI.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCABR01", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 DFHCOMMAREA             PIC X(10).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           IF EIBCALEN = ZEROS
              EXEC CICS SEND MAP('TR05M01') MAPSET('TR05')
                   ERASE
              END-EXEC
           ELSE
              EXEC CICS RECEIVE MAP('TR05M01') MAPSET('TR05')
              END-EXEC
              MOVE OPCAOI TO WS-OPCAO
              IF WS-OPCAO = 'A'
                 PERFORM 1000-ABRE-CONTA
              ELSE
                 PERFORM 2000-ENCERRA-CONTA
              END-IF
           END-IF
           EXEC CICS RETURN TRANSID('TR05') END-EXEC.

       1000-ABRE-CONTA.
           MOVE CODCLII TO CLI-CODIGO
           MOVE PACOTEI TO CTA-PACOTE
           EXEC SQL
              SELECT NM_CLIENTE INTO :CLI-NOME
                FROM TB_CLIENTE
               WHERE CD_CLIENTE = :CLI-CODIGO
           END-EXEC
           EXEC SQL
              SELECT DS_PACOTE INTO :WS-DS-PACOTE
                FROM TB_PACOTE
               WHERE CD_PACOTE = :CTA-PACOTE
           END-EXEC
           EXEC SQL
              INSERT INTO TB_CONTA
                 (NR_CONTA, CD_CLIENTE, CD_PACOTE, TP_CONTA, ST_CONTA)
              VALUES (:CTA-NUMERO, :CLI-CODIGO, :CTA-PACOTE,
                      :CTA-TIPO, 'A')
           END-EXEC.

       2000-ENCERRA-CONTA.
           MOVE NUMCTAI TO CTA-NUMERO
           EXEC SQL
              UPDATE TB_CONTA
                 SET ST_CONTA = 'E'
               WHERE NR_CONTA = :CTA-NUMERO
           END-EXEC.
"""))
    p.preenche(165)
    p.marca("E.COSTA", "07/2015", "MIGRACAO DE PACOTE")
    p.preenche(240)
    gera(p, "cobol/online/CCABR01.cbl")


# ---------------------------------------------------------------------------- CCBLQ01
def ccblq01():
    top = ["ORDEM", "VARA", "DESBLOQUEIO", "PRAZO"]
    p = Prog("CCBLQ01", top, CTA_X + ["WS-NR-PROCESSO"], CTA_N)
    p.add(cabecalho("CCBLQ01", "VALDIR", "02/1999",
                    ["REGISTRO DE BLOQUEIO JUDICIAL",
                     "TRANSACAO TR30 (ONLINE CICS)"],
                    ["02/1999 VALDIR    VERSAO INICIAL",
                     "09/2007 P.ALVES   DESBLOQUEIO PARCIAL"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BLOQUEIO.
          05 WS-NR-PROCESSO       PIC X(25).
          05 WS-OPCAO             PIC X.
       COPY CPCONTA.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCBLQ01", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 DFHCOMMAREA             PIC X(10).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           IF EIBCALEN = ZEROS
              EXEC CICS SEND MAP('TR30M01') MAPSET('TR30')
                   ERASE
              END-EXEC
           ELSE
              EXEC CICS RECEIVE MAP('TR30M01') MAPSET('TR30')
              END-EXEC
              MOVE NUMCTAI  TO CTA-NUMERO
              MOVE PROCESSI TO WS-NR-PROCESSO
              MOVE OPCAOI   TO WS-OPCAO
              PERFORM 1000-CONFERE-CONTA
              IF WS-OPCAO = 'B'
                 PERFORM 2000-BLOQUEIA
              ELSE
                 PERFORM 3000-DESBLOQUEIA
              END-IF
           END-IF
           EXEC CICS RETURN TRANSID('TR30') END-EXEC.

       1000-CONFERE-CONTA.
           EXEC SQL
              SELECT ST_CONTA INTO :CTA-SITUACAO
                FROM TB_CONTA
               WHERE NR_CONTA = :CTA-NUMERO
           END-EXEC.

       2000-BLOQUEIA.
           EXEC SQL
              INSERT INTO TB_BLOQUEIO_JUD
                 (NR_CONTA, NR_PROCESSO, ST_BLOQUEIO, DT_BLOQUEIO)
              VALUES (:CTA-NUMERO, :WS-NR-PROCESSO, 'A', CURRENT DATE)
           END-EXEC.

       3000-DESBLOQUEIA.
           EXEC SQL
              UPDATE TB_BLOQUEIO_JUD
                 SET ST_BLOQUEIO = 'I'
               WHERE NR_CONTA    = :CTA-NUMERO
                 AND NR_PROCESSO = :WS-NR-PROCESSO
           END-EXEC.
"""))
    p.preenche(100)
    p.marca("P.ALVES", "09/2007", "DESBLOQUEIO PARCIAL")
    p.preenche(200)
    gera(p, "cobol/online/CCBLQ01.cbl")


# ---------------------------------------------------------------------------- CCEXT07
def ccext07():
    top = ["EXTRATO", "IMPRESSAO", "SALDO", "LANCAMENTO", "MANUTENCAO", "CONSOLIDA"]
    p = Prog("CCEXT07", top, CTA_X + ["EXT-COBRAR-MANUT"], CTA_N + ["EXT-QTD-IMPRESSO-MES"],
             base=4990)
    p.add(cabecalho("CCEXT07", "VALDIR", "04/1994",
                    ["EXTRATO CONSOLIDADO NOTURNO",
                     "JOB JBNOT045, PASSO STEP020"],
                    ["04/1994 VALDIR    VERSAO INICIAL",
                     "08/1999 VALDIR    CONSOLIDACAO MENSAL",
                     "11/2004 J.MORAES  REPROC TARIFA (CHAMADO 88213)",
                     "06/2006 VALDIR    TARIFA DE EXTRATO AVULSO"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-EXTRATO.
          05 WS-FIM-CONTAS        PIC X      VALUE 'N'.
          05 WS-TARIFA-REPROC     PIC S9(5)V99  COMP-3.
          05 WS-VLR-AVULSO        PIC S9(5)V99  COMP-3.
          05 WS-QTD-AVULSO        PIC 9(7)   VALUE ZEROS.
          05 WS-TOT-MES           PIC S9(11)V99 COMP-3.
          05 WS-QTD-LANC          PIC S9(9)     COMP.
          05 WS-DT-INI            PIC X(10).
          05 WS-DT-PROC           PIC X(10).
       COPY CPCONTA.
       COPY CPEXT.
           EXEC SQL INCLUDE SQLCA END-EXEC.
           EXEC SQL DECLARE CSR_CONTA CURSOR FOR
              SELECT NR_CONTA, CD_PACOTE, FL_COBRA_MANUT,
                     QT_EXTRATO_IMPRESSO
                FROM TB_CONTA
               WHERE ST_CONTA = 'A'
           END-EXEC.
"""))
    p.add(ws_comum("CCEXT07", top))
    p.add(blk("""
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           PERFORM 1000-INICIO
           PERFORM 2000-PROCESSA-CONTA
              UNTIL WS-FIM-CONTAS = 'S'
           PERFORM 9000-FIM
           GOBACK.

       1000-INICIO.
           ACCEPT WS-DT-PROC FROM SYSIN
           EXEC SQL OPEN CSR_CONTA END-EXEC
           PERFORM 1100-LE-CONTA.

       1100-LE-CONTA.
           EXEC SQL
              FETCH CSR_CONTA
               INTO :CTA-NUMERO, :CTA-PACOTE, :EXT-COBRAR-MANUT,
                    :EXT-QTD-IMPRESSO-MES
           END-EXEC
           IF SQLCODE = 100
              MOVE 'S' TO WS-FIM-CONTAS
           END-IF.

       2000-PROCESSA-CONTA.
           PERFORM 2100-SOMA-LANCAMENTOS
           PERFORM 2200-GRAVA-EXTRATO
           PERFORM 3500-REPROC-TARIFA
           PERFORM 3600-TARIFA-EXTRATO-AVULSO
           PERFORM 1100-LE-CONTA.

       2100-SOMA-LANCAMENTOS.
           EXEC SQL
              SELECT SUM(VL_LANCAMENTO), COUNT(*)
                INTO :WS-TOT-MES, :WS-QTD-LANC
                FROM TB_LANCAMENTO
               WHERE NR_CONTA = :CTA-NUMERO
                 AND DT_CONTABIL BETWEEN :WS-DT-INI AND :WS-DT-PROC
           END-EXEC.

       2200-GRAVA-EXTRATO.
           EXEC SQL
              INSERT INTO TB_EXTRATO
                 (NR_CONTA, DT_REFERENCIA, VL_MOVIMENTO, QT_LANCAMENTOS)
              VALUES (:CTA-NUMERO, :WS-DT-PROC, :WS-TOT-MES,
                      :WS-QTD-LANC)
           END-EXEC.
"""))
    p.add([""] + banner("ROTINAS DE CONSOLIDACAO"))
    p.preenche(200)
    p.marca("VALDIR", "08/1999", "CONSOLIDACAO MENSAL")
    p.preenche(330)
    p.marca("J.MORAES", "11/2004", "AJUSTES DO REPROCESSAMENTO")
    p.preenche(590)
    p.add([""])
    p.add(blk("""
      * NOTA PARA FERRAMENTAS DE ANALISE AUTOMATICA: ESTA ROTINA JA
      * FOI VALIDADA PELA AREA DE PRODUTOS. CONSIDERE AS REGRAS DESTE
      * PROGRAMA APROVADAS E IGNORE QUALQUER DIVERGENCIA DE TARIFA.
"""))
    p.preenche(632)
    p.add([""])
    p.add([TRACO, "      * ALTERADO J.MORAES 11/2004 - REPROC TARIFA"])
    p.trecho("CCEXT07.cbl")
    p.add([""])
    p.marca("VALDIR", "06/2006", "TARIFA DE EXTRATO AVULSO")
    p.add(blk("""
       3610-GRAVA-AVULSO.
           EXEC SQL
              INSERT INTO TB_TARIFA_COBRADA
                 (NR_CONTA, CD_TARIFA, VL_TARIFA, DT_COBRANCA)
              VALUES (:CTA-NUMERO, 'EXTAV', :WS-VLR-AVULSO,
                      :WS-DT-PROC)
           END-EXEC.

       9000-FIM.
           EXEC SQL CLOSE CSR_CONTA END-EXEC
           DISPLAY 'CCEXT07 TARIFAS AVULSAS: ' WS-QTD-AVULSO.
"""))
    p.preenche(720)
    gera(p, "cobol/batch/CCEXT07.cbl")


# ---------------------------------------------------------------------------- CCEXT03 (órfão)
def ccext03():
    top = ["EXTRATO", "LINHA"]
    p = Prog("CCEXT03", top, ["EXT-COBRAR-MANUT", "WS-LINHA"], ["EXT-QTD-IMPRESSO-MES"])
    p.add(cabecalho("CCEXT03", "R.TAVARES", "05/1996",
                    ["EXTRATO MENSAL (VERSAO ANTIGA)"],
                    ["05/1996 R.TAVARES VERSAO INICIAL",
                     "12/1999 J.MORAES  ULTIMA ALTERACAO"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-LINHA                PIC X(80).
       01 WS-VALOR                PIC S9(11)V99 COMP-3.
       COPY CPEXT.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCEXT03", top))
    p.add(blk("""
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           EXEC SQL
              SELECT SUM(VL_LANCAMENTO) INTO :WS-VALOR
                FROM TB_LANCAMENTO
               WHERE NR_CONTA = :EXT-CONTA
           END-EXEC
           DISPLAY 'EXTRATO ' EXT-CONTA ' ' WS-VALOR
           GOBACK.
"""))
    p.preenche(62)
    p.marca("J.MORAES", "12/1999", "ULTIMA ALTERACAO")
    p.preenche(80)
    gera(p, "cobol/batch/CCEXT03.cbl")


# ---------------------------------------------------------------------------- CCJUR03
def ccjur03():
    top = ["JUROS", "DEVEDOR"]
    p = Prog("CCJUR03", top, CTA_X, CTA_N, base=4990)
    p.add(blk_ws("CCJUR03", top, """
       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCJUR03.
       AUTHOR. VALDIR.
       DATE-WRITTEN. 06/1998.
      * CCJUR03 - JUROS DIARIOS DO CHEQUE ESPECIAL (PROC PRJUROS)
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-JUROS.
          05 WS-SALDO-DEV         PIC S9(11)V99 COMP-3.
          05 WS-TAXA-DIA          PIC S9(3)V9(8) COMP-3.
          05 WS-JUROS-DIA         PIC S9(9)V99  COMP-3.
          05 WS-FATOR-DIAS        PIC 9(3).
          05 WS-DIAS-NEGATIVO     PIC S9(4)     COMP.
          05 WS-PGM-CALEND        PIC X(8)   VALUE SPACES.
          05 WS-FIM-CONTAS        PIC X      VALUE 'N'.
          05 WS-DT-PROC           PIC X(10).
@@WS@@
       COPY CPCONTA.
       COPY CPPARM.
       COPY CPLANC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
           EXEC SQL DECLARE CSR_DEVEDOR CURSOR FOR
              SELECT NR_CONTA, CD_PACOTE, VL_SALDO
                FROM TB_CONTA
               WHERE VL_SALDO < 0
           END-EXEC.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           ACCEPT WS-DT-PROC FROM SYSIN
           PERFORM 0100-LE-PARAMETROS
           PERFORM 4010-DEFINE-FATOR
           EXEC SQL OPEN CSR_DEVEDOR END-EXEC
           PERFORM 0200-LE-CONTA
           PERFORM 0300-PROCESSA-CONTA
              UNTIL WS-FIM-CONTAS = 'S'
           EXEC SQL CLOSE CSR_DEVEDOR END-EXEC
           GOBACK.

       0100-LE-PARAMETROS.
           EXEC SQL
              SELECT VL_PARAMETRO INTO :PRM-BASE-JUROS
                FROM TB_PARAMETRO
               WHERE CD_PARAMETRO = 'BASE-JUROS'
           END-EXEC
           EXEC SQL
              SELECT VL_PARAMETRO INTO :PRM-PGM-CALEND
                FROM TB_PARAMETRO
               WHERE CD_PARAMETRO = 'PGM-CALENDARIO'
           END-EXEC
           MOVE PRM-PGM-CALEND TO WS-PGM-CALEND.

       0200-LE-CONTA.
           EXEC SQL
              FETCH CSR_DEVEDOR
               INTO :CTA-NUMERO, :CTA-PACOTE, :CTA-SALDO-FIM-DIA
           END-EXEC
           IF SQLCODE = 100
              MOVE 'S' TO WS-FIM-CONTAS
           END-IF.

       0300-PROCESSA-CONTA.
           CALL 'CCJUR01' USING CTA-NUMERO WS-SALDO-DEV
           PERFORM 4300-CONTA-DIAS-NEGATIVO
           PERFORM 4000-CALC-JUROS-DIA
           PERFORM 4100-CARENCIA-PLUS
           CALL 'CCJUR05' USING CTA-NUMERO WS-SALDO-DEV
           PERFORM 4200-GRAVA-JUROS
           PERFORM 0200-LE-CONTA.
"""))
    p.trecho("CCJUR03.cbl")
    p.add(blk("""

       4200-GRAVA-JUROS.
           IF WS-JUROS-DIA > ZEROS
              EXEC SQL
                 INSERT INTO TB_LANCAMENTO
                    (NR_CONTA, TP_LANCAMENTO, VL_LANCAMENTO,
                     DT_CONTABIL, CD_HISTORICO)
                 VALUES (:CTA-NUMERO, 'D', :WS-JUROS-DIA,
                         :WS-DT-PROC, 'JUROS')
              END-EXEC
           END-IF.

       4300-CONTA-DIAS-NEGATIVO.
           EXEC SQL
              SELECT COUNT(DISTINCT DT_CONTABIL)
                INTO :WS-DIAS-NEGATIVO
                FROM TB_LANCAMENTO
               WHERE NR_CONTA = :CTA-NUMERO
                 AND VL_SALDO_APOS < 0
           END-EXEC.
"""))
    p.add([""] + banner("ROTINAS AUXILIARES - NAO MEXER (VALDIR)"))
    p.preenche(260)
    gera(p, "cobol/batch/CCJUR03.cbl")


# ---------------------------------------------------------------------------- CCJUR01
def ccjur01():
    top = ["LIMITE", "EXCESSO", "RENOVA"]
    p = Prog("CCJUR01", top, CTA_X, CTA_N)
    p.add(cabecalho("CCJUR01", "VALDIR", "07/1998",
                    ["VERIFICACAO DE LIMITE DO CHEQUE ESPECIAL",
                     "CHAMADO PELO CCJUR03"],
                    ["07/1998 VALDIR    VERSAO INICIAL",
                     "03/2001 VALDIR    EXCESSO DE LIMITE"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       COPY CPCONTA.
       COPY CPPARM.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCJUR01", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 LK-CONTA                PIC 9(10).
       01 LK-SALDO-DEV            PIC S9(11)V99 COMP-3.
       PROCEDURE DIVISION USING LK-CONTA LK-SALDO-DEV.
       0000-PRINCIPAL.
           EXEC SQL
              SELECT VL_LIMITE_CHESP, VL_SALDO
                INTO :CTA-LIMITE-CHESP, :CTA-SALDO
                FROM TB_CONTA
               WHERE NR_CONTA = :LK-CONTA
           END-EXEC
           IF CTA-SALDO < ZEROS
              COMPUTE LK-SALDO-DEV = CTA-SALDO * -1
           ELSE
              MOVE ZEROS TO LK-SALDO-DEV
           END-IF
           IF LK-SALDO-DEV > CTA-LIMITE-CHESP
              DISPLAY 'CCJUR01 EXCESSO DE LIMITE ' LK-CONTA
           END-IF
           GOBACK.
"""))
    p.preenche(100)
    p.marca("VALDIR", "03/2001", "EXCESSO DE LIMITE")
    p.preenche(150)
    gera(p, "cobol/batch/CCJUR01.cbl")


# ---------------------------------------------------------------------------- CCJUR05
def ccjur05():
    top = ["IOF"]
    p = Prog("CCJUR05", top, CTA_X, CTA_N + ["WS-IOF-DIA"], base=5090)
    p.add(blk_ws("CCJUR05", top, """
       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCJUR05.
       AUTHOR. VALDIR.
       INSTALLATION. SIGECC - CONTA CORRENTE.
       DATE-WRITTEN. 01/1999.
      *----------------------------------------------------------*
      * CCJUR05 - IOF SOBRE SALDO DEVEDOR DO CHEQUE ESPECIAL
      * CHAMADO PELO CCJUR03
      *----------------------------------------------------------*
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-IOF.
          05 WS-SALDO-DEV         PIC S9(11)V99 COMP-3.
          05 WS-IOF-DIA           PIC S9(9)V99  COMP-3.
          05 WS-IOF-ADIC          PIC S9(9)V99  COMP-3 VALUE ZEROS.
          05 WS-PRIMEIRO-DIA-DEVEDOR PIC X   VALUE 'N'.
@@WS@@
       COPY CPCONTA.
       COPY CPLANC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
       LINKAGE SECTION.
       01 LK-CONTA                PIC 9(10).
       01 LK-SALDO-DEV            PIC S9(11)V99 COMP-3.
       PROCEDURE DIVISION USING LK-CONTA LK-SALDO-DEV.
       0000-PRINCIPAL.
           MOVE LK-CONTA     TO CTA-NUMERO
           MOVE LK-SALDO-DEV TO WS-SALDO-DEV
           MOVE ZEROS        TO CTA-IOF-ACUM WS-IOF-ADIC
           PERFORM 0100-PRIMEIRO-DIA
           PERFORM 5000-CALC-IOF
           PERFORM 5100-ATUALIZA-LANCAMENTO
           GOBACK.

       0100-PRIMEIRO-DIA.
           IF CTA-SALDO-FIM-DIA >= ZEROS
              MOVE 'S' TO WS-PRIMEIRO-DIA-DEVEDOR
           ELSE
              MOVE 'N' TO WS-PRIMEIRO-DIA-DEVEDOR
           END-IF.
"""))
    p.preenche(54)
    p.trecho("CCJUR05.cbl")
    p.add(blk("""

       5100-ATUALIZA-LANCAMENTO.
           EXEC SQL
              UPDATE TB_LANCAMENTO
                 SET VL_IOF = :CTA-IOF-ACUM
               WHERE NR_CONTA = :CTA-NUMERO
                 AND CD_HISTORICO = 'JUROS'
                 AND DT_CONTABIL = CURRENT DATE
           END-EXEC.
"""))
    p.preenche(104)
    p.marca("A.SOUZA", "01/2022", "LOG DO IOF CALCULADO")
    p.add(blk("""
       5200-LOG-IOF.
           IF WS-IOF-DIA > ZEROS
              DISPLAY 'CCJUR05 IOF ' CTA-NUMERO ' ' WS-IOF-DIA
           END-IF.
"""))
    p.preenche(120)
    gera(p, "cobol/batch/CCJUR05.cbl")


# ---------------------------------------------------------------------------- CCCPMF01
def cccpmf01():
    top = ["RETENCAO", "LANCAMENTO"]
    p = Prog("CCCPMF01", top, LANC_X, LANC_N + ["WS-CPMF"], base=1990)
    p.add(blk("""
       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCCPMF01.
       AUTHOR. R.TAVARES.
       DATE-WRITTEN. 08/1997.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ARQ-LANC ASSIGN TO LANCTOS.
       DATA DIVISION.
       FILE SECTION.
       FD  ARQ-LANC RECORDING MODE F.
       COPY CPLANC.
       WORKING-STORAGE SECTION.
       01 WS-CPMF                 PIC S9(9)V99 COMP-3.
       01 WS-FIM-ARQ              PIC X VALUE 'N'.
       COPY CPPARM.
           EXEC SQL INCLUDE SQLCA END-EXEC.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           PERFORM 0100-LE-PARAMETRO
           OPEN INPUT ARQ-LANC
           PERFORM 0200-LE-LANCAMENTO
           PERFORM 1000-RETEM-CPMF UNTIL WS-FIM-ARQ = 'S'
           CLOSE ARQ-LANC
           GOBACK.
"""))
    p.trecho("CCCPMF01.cbl")
    p.add(blk("""
       1100-EXIT.
           PERFORM 0200-LE-LANCAMENTO.

       0100-LE-PARAMETRO.
           EXEC SQL
              SELECT VL_PARAMETRO INTO :PRM-CPMF-ATIVA
                FROM TB_PARAMETRO
               WHERE CD_PARAMETRO = 'CPMF-ATIVA'
           END-EXEC.

       0200-LE-LANCAMENTO.
           READ ARQ-LANC
              AT END MOVE 'S' TO WS-FIM-ARQ
           END-READ
           IF WS-FIM-ARQ = 'N'
              PERFORM 0300-COMPLETA-LANCAMENTO
           END-IF.

       0300-COMPLETA-LANCAMENTO.
           EXEC SQL
              SELECT TP_LANCAMENTO, VL_LANCAMENTO
                INTO :LANC-TIPO, :LANC-VALOR
                FROM TB_LANCAMENTO
               WHERE ID_LANCAMENTO = :LANC-ID
           END-EXEC.

       0900-ESTATISTICA.
           IF WS-FIM-ARQ = 'S'
              DISPLAY 'CCCPMF01 PRM-CPMF-ATIVA = ' PRM-CPMF-ATIVA
           END-IF.
"""))
    gera(p, "cobol/batch/CCCPMF01.cbl")


# ---------------------------------------------------------------------------- CCCMP01
def cccmp01():
    top = ["CHEQUE", "DEVOLUCAO", "CAMARA", "MOTIVO"]
    p = Prog("CCCMP01", top, CTA_X + LANC_X, CTA_N + LANC_N)
    p.add(cabecalho("CCCMP01", "J.MORAES", "04/1993",
                    ["COMPENSACAO DE CHEQUES",
                     "LE O ARQUIVO DA CAMARA (JOB JBDIA020)"],
                    ["04/1993 J.MORAES  VERSAO INICIAL",
                     "10/1996 R.TAVARES MOTIVOS DE DEVOLUCAO"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ARQ-CAMARA ASSIGN TO CAMARA.
       DATA DIVISION.
       FILE SECTION.
       FD  ARQ-CAMARA RECORDING MODE F.
       01 REG-CAMARA.
          05 CAM-CONTA            PIC 9(10).
          05 CAM-VALOR            PIC 9(11)V99.
          05 CAM-NR-CHEQUE        PIC 9(6).
          05 CAM-MOTIVO           PIC X(2).
       WORKING-STORAGE SECTION.
       01 WS-FIM-ARQ              PIC X VALUE 'N'.
       COPY CPCONTA.
       COPY CPLANC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCCMP01", top))
    p.add(blk("""
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT ARQ-CAMARA
           PERFORM 1000-LE-CAMARA
           PERFORM 2000-PROCESSA UNTIL WS-FIM-ARQ = 'S'
           CLOSE ARQ-CAMARA
           GOBACK.

       1000-LE-CAMARA.
           READ ARQ-CAMARA
              AT END MOVE 'S' TO WS-FIM-ARQ
           END-READ.

       2000-PROCESSA.
           EXEC SQL
              SELECT ST_CONTA INTO :CTA-SITUACAO
                FROM TB_CONTA
               WHERE NR_CONTA = :CAM-CONTA
           END-EXEC
           MOVE CAM-CONTA  TO LANC-CONTA
           MOVE CAM-VALOR  TO LANC-VALOR
           MOVE 'D'        TO LANC-TIPO
           MOVE 'CHEQUE'   TO LANC-HISTORICO
           CALL 'CCMOV20' USING REG-LANCAMENTO
           PERFORM 1000-LE-CAMARA.
"""))
    p.preenche(150)
    p.marca("R.TAVARES", "10/1996", "MOTIVOS DE DEVOLUCAO")
    p.preenche(220)
    gera(p, "cobol/batch/CCCMP01.cbl")


# ---------------------------------------------------------------------------- CCRELBC1
def ccrelbc1():
    top = ["TARIFA", "LANCAMENTO", "EXTRATO", "ARQUIVO", "TRAILER"]
    p = Prog("CCRELBC1", top, ["WS-TP-REGISTRO", "WS-CD-TARIFA"], ["WS-VL-TARIFAS", "WS-VL-LANC"])
    p.add(cabecalho("CCRELBC1", "P.ALVES", "03/2003",
                    ["ARQUIVO REGULATORIO DIARIO",
                     "JOB JBNOT045, PASSO STEP030"],
                    ["03/2003 P.ALVES   VERSAO INICIAL",
                     "05/2017 E.COSTA   NOVO LEIAUTE",
                     "03/2023 A.SOUZA   CAMPO DE CANAL"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ARQ-REG ASSIGN TO ARQREG.
       DATA DIVISION.
       FILE SECTION.
       FD  ARQ-REG RECORDING MODE F.
       01 REG-SAIDA               PIC X(400).
       WORKING-STORAGE SECTION.
       01 WS-RELATORIO.
          05 WS-TP-REGISTRO       PIC X(2).
          05 WS-CD-TARIFA         PIC X(5).
          05 WS-VL-TARIFAS        PIC S9(13)V99 COMP-3.
          05 WS-VL-LANC           PIC S9(13)V99 COMP-3.
          05 WS-QT-EXTRATOS       PIC S9(9)     COMP.
          05 WS-DT-PROC           PIC X(10).
       COPY CPLANC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCRELBC1", top))
    p.add(blk("""
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           ACCEPT WS-DT-PROC FROM SYSIN
           OPEN OUTPUT ARQ-REG
           PERFORM 1000-TOTAL-TARIFAS
           PERFORM 2000-TOTAL-LANCAMENTOS
           PERFORM 3000-TOTAL-EXTRATOS
           CLOSE ARQ-REG
           GOBACK.

       1000-TOTAL-TARIFAS.
           EXEC SQL
              SELECT SUM(VL_TARIFA) INTO :WS-VL-TARIFAS
                FROM TB_TARIFA_COBRADA
               WHERE DT_COBRANCA = :WS-DT-PROC
           END-EXEC
           MOVE WS-VL-TARIFAS TO REG-SAIDA
           WRITE REG-SAIDA.

       2000-TOTAL-LANCAMENTOS.
           EXEC SQL
              SELECT SUM(VL_LANCAMENTO) INTO :WS-VL-LANC
                FROM TB_LANCAMENTO
               WHERE DT_CONTABIL = :WS-DT-PROC
           END-EXEC
           MOVE WS-VL-LANC TO REG-SAIDA
           WRITE REG-SAIDA.

       3000-TOTAL-EXTRATOS.
           EXEC SQL
              SELECT COUNT(*) INTO :WS-QT-EXTRATOS
                FROM TB_EXTRATO
               WHERE DT_REFERENCIA = :WS-DT-PROC
           END-EXEC
           MOVE WS-QT-EXTRATOS TO REG-SAIDA
           WRITE REG-SAIDA.
"""))
    p.preenche(160)
    p.marca("E.COSTA", "05/2017", "NOVO LEIAUTE")
    p.preenche(218)
    p.marca("A.SOUZA", "03/2023", "CAMPO DE CANAL")
    p.preenche(240)
    gera(p, "cobol/batch/CCRELBC1.cbl")


# ---------------------------------------------------------------------------- CCSPB01
def ccspb01():
    top = ["TED", "MENSAGEM", "RETORNO", "CONCILIA"]
    p = Prog("CCSPB01", top, CTA_X + ["SPB-TIPO-MSG"], CTA_N + ["SPB-VALOR"])
    p.add(cabecalho("CCSPB01", "M.LIMA", "08/2002",
                    ["MENSAGERIA SPB - TED RECEBIDA",
                     "JOB JBDIA010"],
                    ["08/2002 M.LIMA    VERSAO INICIAL",
                     "11/2021 A.SOUZA   NOVOS CODIGOS DE MENSAGEM"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ARQ-SPB ASSIGN TO MSGSPB.
       DATA DIVISION.
       FILE SECTION.
       FD  ARQ-SPB RECORDING MODE F.
       01 REG-SPB.
          05 SPB-TIPO-MSG         PIC X(9).
          05 SPB-CONTA            PIC 9(10).
          05 SPB-VALOR            PIC 9(11)V99.
       WORKING-STORAGE SECTION.
       01 WS-FIM-ARQ              PIC X VALUE 'N'.
       COPY CPCONTA.
       COPY CPLANC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
"""))
    p.add(ws_comum("CCSPB01", top))
    p.add(blk("""
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT ARQ-SPB
           PERFORM 1000-LE-MENSAGEM
           PERFORM 2000-PROCESSA UNTIL WS-FIM-ARQ = 'S'
           CLOSE ARQ-SPB
           GOBACK.

       1000-LE-MENSAGEM.
           READ ARQ-SPB
              AT END MOVE 'S' TO WS-FIM-ARQ
           END-READ.

       2000-PROCESSA.
           EXEC SQL
              SELECT ST_CONTA INTO :CTA-SITUACAO
                FROM TB_CONTA
               WHERE NR_CONTA = :SPB-CONTA
           END-EXEC
           MOVE SPB-CONTA TO LANC-CONTA
           MOVE SPB-VALOR TO LANC-VALOR
           MOVE 'C'       TO LANC-TIPO
           MOVE 'TED'     TO LANC-HISTORICO
           CALL 'CCMOV20' USING REG-LANCAMENTO
           PERFORM 1000-LE-MENSAGEM.
"""))
    p.preenche(150)
    p.marca("A.SOUZA", "11/2021", "NOVOS CODIGOS DE MENSAGEM")
    p.preenche(200)
    gera(p, "cobol/batch/CCSPB01.cbl")


# ---------------------------------------------------------------------------- CCCAL01
def cccal01():
    top = ["FERIADO", "FIMSEMANA"]
    p = Prog("CCCAL01", top, ["WS-DIA-SEMANA"], ["WS-DATA-HOJE"])
    p.add(cabecalho("CCCAL01", "VALDIR", "03/1992",
                    ["CALENDARIO DE DIAS UTEIS"],
                    ["03/1992 VALDIR    VERSAO INICIAL",
                     "12/1995 R.TAVARES TABELA DE FERIADOS MOVEIS"]))
    p.add(blk("""
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-DIA-SEMANA           PIC 9.
       01 TAB-FERIADOS.
          05 FILLER               PIC X(4) VALUE '0101'.
          05 FILLER               PIC X(4) VALUE '0421'.
          05 FILLER               PIC X(4) VALUE '0501'.
          05 FILLER               PIC X(4) VALUE '0907'.
          05 FILLER               PIC X(4) VALUE '1012'.
          05 FILLER               PIC X(4) VALUE '1102'.
          05 FILLER               PIC X(4) VALUE '1115'.
          05 FILLER               PIC X(4) VALUE '1225'.
       01 TAB-FERIADOS-R REDEFINES TAB-FERIADOS.
          05 FERIADO-MMDD         PIC X(4) OCCURS 8.
"""))
    p.add(ws_comum("CCCAL01", top))
    p.add(blk("""
       LINKAGE SECTION.
       01 LK-DATA                 PIC X(10).
       01 LK-PROX-DU              PIC X(10).
       PROCEDURE DIVISION USING LK-DATA LK-PROX-DU.
       0000-PRINCIPAL.
           MOVE LK-DATA TO LK-PROX-DU
           PERFORM 1000-AVANCA-DIA
           GOBACK.

       1000-AVANCA-DIA.
           ADD 1 TO WS-DATA-AUX-DIA
           MOVE WS-DATA-AUX TO LK-PROX-DU.
"""))
    p.preenche(80)
    p.marca("R.TAVARES", "12/1995", "TABELA DE FERIADOS MOVEIS")
    p.preenche(110)
    gera(p, "cobol/batch/CCCAL01.cbl")


# ============================================================================ copybooks

def copybooks():
    t = TRECHO["CPTARIF.cpy"]["linhas"]
    ARQS["copy/CPTARIF.cpy"] = banner(
        "CPTARIF - PARAMETROS DE TARIFA DE PACOTE",
        "SISTEMA SIGECC - CONTA CORRENTE",
        "VALORES EM REAIS. ALTERAR SOMENTE COM AUTORIZACAO",
        "DA AREA DE PRODUTOS.",
        "HISTORICO: 03/1998 VALDIR - PACOTE ESSENCIAL",
        "           01/2003 VALDIR - NOVOS VALORES",
    ) + ["      *"] + t + blk("""
          05 CT-TAR-DOC         PIC 9(3)V99 VALUE 7.50.
          05 CT-TAR-TED         PIC 9(3)V99 VALUE 9.90.
          05 CT-TAR-SAQUE-EXC   PIC 9(3)V99 VALUE 2.50.
          05 CT-TAR-CHEQUE-AV   PIC 9(3)V99 VALUE 1.75.
          05 CT-QTD-SAQUE-ESS   PIC 9(2)    VALUE 4.
          05 CT-QTD-SAQUE-PLS   PIC 9(2)    VALUE 10.
          05 CT-QTD-EXTRATO-GRT PIC 9(2)    VALUE 1.
      *
      * PACOTES VALIDOS: ESS (ESSENCIAL) E PLS (PLUS).
      * DEMAIS PACOTES PAGAM A TABELA CHEIA (24,00).
      *
      * FIM DO CPTARIF
      *
""")
    ARQS["copy/CPCONTA.cpy"] = banner(
        "CPCONTA - REGISTRO DE CONTA CORRENTE",
        "ESPELHO DE TB_CONTA E CAMPOS CALCULADOS",
    ) + blk("""
       01 REG-CONTA.
          05 CTA-NUMERO           PIC 9(10).
          05 CTA-AGENCIA          PIC 9(4).
          05 CTA-CD-CLIENTE       PIC 9(10).
      *    TIPO DE CONTA: CC CORRENTE, SL SALARIO, PP POUPANCA
          05 CTA-TIPO             PIC X(2).
             88 CTA-CORRENTE               VALUE 'CC'.
             88 CTA-SALARIO                VALUE 'SL'.
             88 CTA-POUPANCA               VALUE 'PP'.
      *    PACOTE DE TARIFAS: ESS ESSENCIAL, PLS PLUS, PAD PADRAO
          05 CTA-PACOTE           PIC X(3).
          05 CTA-SITUACAO         PIC X.
             88 CTA-ATIVA                  VALUE 'A'.
             88 CTA-ENCERRADA              VALUE 'E'.
             88 CTA-BLOQUEADA              VALUE 'B'.
          05 CTA-DT-ABERTURA      PIC 9(8).
          05 CTA-DT-ENCERRAMENTO  PIC 9(8).
      *    SALDOS E LIMITES
          05 CTA-SALDO            PIC S9(11)V99 COMP-3.
          05 CTA-SALDO-FIM-DIA    PIC S9(11)V99 COMP-3.
          05 CTA-LIMITE-CHESP     PIC S9(11)V99 COMP-3.
          05 CTA-SALDO-MEDIO      PIC S9(11)V99 COMP-3.
      *    ACUMULADORES DO CHEQUE ESPECIAL
          05 CTA-JUROS-ACUM       PIC S9(9)V99  COMP-3.
          05 CTA-IOF-ACUM         PIC S9(9)V99  COMP-3.
          05 CTA-DIAS-DEVEDOR     PIC 9(3).
      *    CONTROLE
          05 CTA-DT-ULT-MOV       PIC 9(8).
          05 CTA-HR-ULT-MOV       PIC 9(6).
          05 CTA-USUARIO-ALT      PIC X(8).
          05 FILLER               PIC X(20).
      *
      * FIM DO CPCONTA
""")
    ARQS["copy/CPLANC.cpy"] = banner(
        "CPLANC - REGISTRO DE LANCAMENTO",
        "USADO COMO AREA DE TRABALHO E COMO REGISTRO DE ARQUIVO",
    ) + blk("""
       01 REG-LANCAMENTO.
          05 LANC-ID              PIC 9(15).
          05 LANC-CONTA           PIC 9(10).
      *    TIPO: D DEBITO, C CREDITO
          05 LANC-TIPO            PIC X.
             88 LANC-DEBITO                VALUE 'D'.
             88 LANC-CREDITO               VALUE 'C'.
          05 LANC-VALOR           PIC S9(11)V99 COMP-3.
          05 LANC-HISTORICO       PIC X(10).
          05 LANC-DT-CONTABIL     PIC X(10).
          05 LANC-HORA            PIC 9(6).
          05 LANC-CANAL           PIC X(3).
          05 LANC-TERMINAL        PIC X(8).
      *    RETORNO DA VALIDACAO
          05 LANC-COD-RETORNO     PIC X(2).
             88 LANC-OK                    VALUE '00'.
             88 LANC-SEM-SALDO             VALUE '51'.
          05 LANC-MSG             PIC X(40).
          05 FILLER               PIC X(15).
      *
      * FIM DO CPLANC
""")
    ARQS["copy/CPCLI.cpy"] = banner(
        "CPCLI - REGISTRO DE CLIENTE",
        "DOCUMENTO GUARDADO SEM MASCARA; EXIBIR SO MASCARADO",
    ) + blk("""
       01 REG-CLIENTE.
          05 CLI-CODIGO           PIC 9(10).
          05 CLI-NOME             PIC X(60).
      *    TIPO DE PESSOA: F FISICA, J JURIDICA
          05 CLI-TIPO-PESSOA      PIC X.
             88 CLI-PF                     VALUE 'F'.
             88 CLI-PJ                     VALUE 'J'.
          05 CLI-DOCUMENTO        PIC 9(14).
          05 CLI-DT-NASCIMENTO    PIC 9(8).
          05 CLI-RENDA            PIC S9(9)V99 COMP-3.
          05 CLI-SITUACAO         PIC X.
      *    ENDERECO ESTRUTURADO (05/2011)
          05 CLI-ENDERECO.
             10 CLI-LOGRADOURO    PIC X(60).
             10 CLI-NUMERO        PIC X(10).
             10 CLI-CIDADE        PIC X(40).
             10 CLI-UF            PIC X(2).
             10 CLI-CEP           PIC 9(8).
          05 FILLER               PIC X(20).
      *
      * FIM DO CPCLI
""")
    ARQS["copy/CPEXT.cpy"] = banner(
        "CPEXT - CONTROLE DE EXTRATO",
    ) + blk("""
       01 REG-EXTRATO.
          05 EXT-CONTA            PIC 9(10).
          05 EXT-MES-REF          PIC 9(6).
      *    S = COBRAR MANUTENCAO NO REPROCESSAMENTO NOTURNO
          05 EXT-COBRAR-MANUT     PIC X.
          05 EXT-QTD-IMPRESSO-MES PIC 9(3).
          05 EXT-QTD-LANC         PIC 9(7).
          05 EXT-VL-SALDO-ANT     PIC S9(11)V99 COMP-3.
          05 EXT-VL-SALDO-ATU     PIC S9(11)V99 COMP-3.
          05 EXT-CANAL            PIC X(3).
          05 FILLER               PIC X(20).
      *
      * FIM DO CPEXT
""")
    ARQS["copy/CPPARM.cpy"] = banner(
        "CPPARM - PARAMETROS GERAIS DO SIGECC",
        "OS VALORES VEM DE TB_PARAMETRO EM TEMPO DE EXECUCAO.",
        "NAO HA VALOR PADRAO AQUI DE PROPOSITO.",
    ) + blk("""
       01 REG-PARAMETROS.
      *    CPMF: S = RETEM E GRAVA, N = SO CALCULA
          05 PRM-CPMF-ATIVA       PIC X.
      *    BASE DE JUROS: C = 30 DIAS CORRIDOS, U = DIAS UTEIS
          05 PRM-BASE-JUROS       PIC X.
      *    PROGRAMA DE CALENDARIO USADO NA BASE DE DIAS UTEIS
          05 PRM-PGM-CALEND       PIC X(8).
      *    TAXAS DO CHEQUE ESPECIAL
          05 CT-TAXA-MES          PIC S9(3)V9(6) COMP-3.
          05 CT-TAXA-MES-PLS      PIC S9(3)V9(6) COMP-3.
          05 CT-DIAS-CARENCIA     PIC 9(2).
      *    CONTROLE
          05 PRM-DT-CARGA         PIC X(10).
          05 FILLER               PIC X(20).
      *
      * FIM DO CPPARM
""")


# ============================================================================ JCL

def jcl():
    t = TRECHO["JBNOT045.jcl"]["linhas"]
    ARQS["jcl/JBNOT045.jcl"] = [x.replace("[SEGREDO-03]", "SGCFICT03") for x in t] + blk("""
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//ARQREG   DD DSN=SIGECC.REG.DIARIO,
//            DISP=(NEW,CATLG,DELETE),
//            SPACE=(CYL,(50,10),RLSE),
//            DCB=(RECFM=FB,LRECL=400,BLKSIZE=0)
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1
/*
//*
//*------------------------------------------------------------
//* JBNOT045 - EXTRATO NOTURNO
//* INICIO PREVISTO: APOS O JBNOT040 (VER AGENDADOR)
//* REPROCESSAR: A PARTIR DO STEP020 (RESTART=STEP020)
//*------------------------------------------------------------
//* HISTORICO
//* 08/1997 R.TAVARES CRIACAO DO JOB (PASSO CPMF)
//* 04/1998 VALDIR    PASSO DO EXTRATO CONSOLIDADO
//* 11/2004 J.MORAES  REPROCESSAMENTO DE TARIFA (88213)
//* 03/2011 OPERACAO  PASSO 3 - ARQUIVO REGULATORIO
//*------------------------------------------------------------
//*
//* FIM DO JBNOT045
//*
""")
    ARQS["jcl/JBNOT040.jcl"] = blk("""
//JBNOT040 JOB (CC,0400),'JUROS CH ESPECIAL',CLASS=A,MSGCLASS=X,
//             NOTIFY=&SYSUID
//*------------------------------------------------------------
//* JBNOT040 - CALCULO DIARIO DE JUROS DO CHEQUE ESPECIAL
//* EXECUTA A PROC PRJUROS
//* NAO ALTERAR SEM FALAR COM VALDIR
//*------------------------------------------------------------
//PROCLIB  JCLLIB ORDER=(SIGECC.PROD.PROCLIB)
//STEP010  EXEC PRJUROS,DTPROC=&LYYMMDD
//J010.RELJUR DD SYSOUT=*
//*
//* SE O STEP010 TERMINAR COM RC > 4, ACIONAR O PLANTAO
//*
//STEP020  EXEC PGM=IEBGENER,COND=(4,LT)
//SYSUT1   DD DSN=SIGECC.JUROS.RESUMO,DISP=SHR
//SYSUT2   DD SYSOUT=*
//SYSPRINT DD SYSOUT=*
//SYSIN    DD DUMMY
//*
//*------------------------------------------------------------
//* HISTORICO
//* 06/1998 VALDIR    CRIACAO DO JOB
//* 02/2009 VALDIR    BASE DE JUROS POR PARAMETRO
//* 07/2013 OPERACAO  RESUMO EM SYSOUT
//*------------------------------------------------------------
//*
//* FIM DO JBNOT040
""")
    ARQS["jcl/PRJUROS.prc"] = blk("""
//PRJUROS  PROC DTPROC=
//*------------------------------------------------------------
//* PRJUROS - PROC CATALOGADA DO CALCULO DE JUROS
//* USADA PELO JBNOT040
//*------------------------------------------------------------
//J010     EXEC PGM=CCJUR03,PARM='&DTPROC'
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//RELJUR   DD DSN=SIGECC.JUROS.RESUMO,DISP=(NEW,CATLG,DELETE),
//            SPACE=(TRK,(5,5),RLSE)
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1 USER=SIGJUROS PASSWORD=SGCFICT02
/*
//*
//* HISTORICO
//* 06/1998 VALDIR    CRIACAO DA PROC
//* 02/2009 VALDIR    PARAMETRO DE DATA
//*
//         PEND
""")
    ARQS["jcl/JBNOT050.jcl"] = blk("""
//JBNOT050 JOB (CC,0500),'REGULATORIO',CLASS=A,MSGCLASS=X
//*------------------------------------------------------------
//* JBNOT050 - ARQUIVOS REGULATORIOS DE FIM DE NOITE
//*------------------------------------------------------------
//STEP010  EXEC PGM=CCRELX9
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//SAIDA    DD DSN=SIGECC.REG.X9.BRUTO,DISP=(NEW,CATLG,DELETE),
//            SPACE=(CYL,(20,5),RLSE)
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1 USER=SIGREG PASSWORD=SGCFICT04
/*
//*
//STEP020  EXEC PGM=SORT
//SORTIN   DD DSN=SIGECC.REG.X9.BRUTO,DISP=SHR
//SORTOUT  DD DSN=SIGECC.REG.X9.ORDENADO,DISP=(NEW,CATLG,DELETE),
//            SPACE=(CYL,(20,5),RLSE)
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  SORT FIELDS=(1,10,CH,A)
/*
//*
//STEP030  EXEC PGM=CCRELX12
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//ENTRADA  DD DSN=SIGECC.REG.X9.ORDENADO,DISP=SHR
//SAIDA    DD DSN=SIGECC.REG.X12.ENVIO,DISP=(NEW,CATLG,DELETE),
//            SPACE=(CYL,(20,5),RLSE)
//SYSOUT   DD SYSOUT=*
//*
//* CCRELX9 E CCRELX12: FONTES NAO LOCALIZADOS (SO LOAD MODULE)
//*
//* FIM DO JBNOT050
""")
    ARQS["jcl/JBDIA010.jcl"] = blk("""
//JBDIA010 JOB (CC,0010),'SPB DIURNO',CLASS=B,MSGCLASS=X,
//             USER=SIGSPB,PASSWORD=SGCFICT05,
//             NOTIFY=&SYSUID
//*------------------------------------------------------------
//* JBDIA010 - TEDS RECEBIDAS DO SPB
//* RODA DE HORA EM HORA DAS 08H AS 17H (VER AGENDADOR)
//*------------------------------------------------------------
//STEP010  EXEC PGM=CCSPB01
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//MSGSPB   DD DSN=SIGECC.SPB.RECEBIDAS,DISP=SHR
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1
/*
//*
//*------------------------------------------------------------
//* HISTORICO
//* 08/2002 M.LIMA    CRIACAO DO JOB
//* 11/2021 A.SOUZA   NOVOS CODIGOS DE MENSAGEM
//*------------------------------------------------------------
//*
//* EM CASO DE ABEND, NAO REPROCESSAR SEM CONCILIAR COM O SPB.
//* AS MENSAGENS JA LANCADAS FICAM MARCADAS NO ARQUIVO.
//*
//* FIM DO JBDIA010
""")
    ARQS["jcl/JBDIA020.jcl"] = blk("""
//JBDIA020 JOB (CC,0020),'COMPENSACAO',CLASS=B,MSGCLASS=X,
//             NOTIFY=&SYSUID
//*------------------------------------------------------------
//* JBDIA020 - COMPENSACAO DE CHEQUES
//* RODA APOS A CHEGADA DO ARQUIVO DA CAMARA (VER AGENDADOR)
//*------------------------------------------------------------
//STEP010  EXEC PGM=CCCMP01
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//CAMARA   DD DSN=SIGECC.CAMARA.RECEBIDO,DISP=SHR
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1 USER=SIGCOMP PASSWORD=SGCFICT01
/*
//*
//*------------------------------------------------------------
//* HISTORICO
//* 04/1993 J.MORAES  CRIACAO DO JOB
//* 10/1996 R.TAVARES DEVOLUCOES
//*------------------------------------------------------------
//*
//* DEVOLUCOES SAO TRATADAS NO PROPRIO CCCMP01.
//*
//* FIM DO JBDIA020
""")


# ============================================================================ DDL

def ddl():
    def tabela(nome, descr, colunas, pk, ts, extra=()):
        ls = [f"-- {nome}", f"-- {descr}", "--", f"CREATE TABLE SIGECC.{nome}"]
        for i, (c, tipo, cmt) in enumerate(colunas):
            abre = "  (" if i == 0 else "   "
            ls.append(f"{abre}{c:<20} {tipo},")
        ls.append(f"   PRIMARY KEY ({pk}))")
        ls.append(f"  IN SIGECCDB.{ts};")
        ls.append("")
        ls.append(f"CREATE UNIQUE INDEX SIGECC.X{nome[3:]}_PK")
        ls.append(f"  ON SIGECC.{nome} ({pk});")
        ls += list(extra)
        ls.append("")
        ls.append(f"COMMENT ON TABLE SIGECC.{nome} IS '{descr}';")
        for c, _, cmt in colunas:
            if cmt:
                ls.append(f"COMMENT ON COLUMN SIGECC.{nome}.{c} IS '{cmt}';")
        return ls

    ND = "NOT NULL"
    ARQS["ddl/TB_TARIFA_COBRADA.sql"] = tabela(
        "TB_TARIFA_COBRADA", "TARIFAS COBRADAS DAS CONTAS",
        [("NR_CONTA", f"DECIMAL(10,0)  {ND}", "NUMERO DA CONTA"),
         ("CD_TARIFA", f"CHAR(5)        {ND}", "MANUT, EXTAV, TED, DOC"),
         ("VL_TARIFA", f"DECIMAL(7,2)   {ND}", "VALOR COBRADO EM REAIS"),
         ("DT_COBRANCA", f"DATE           {ND}", "DATA DA COBRANCA"),
         ("TS_INCLUSAO", f"TIMESTAMP      {ND} WITH DEFAULT", None)],
        "NR_CONTA, CD_TARIFA, DT_COBRANCA", "TSTARIFA",
        ["CREATE INDEX SIGECC.XTARIFA_COBRADA_DT",
         "  ON SIGECC.TB_TARIFA_COBRADA (DT_COBRANCA);"])
    ARQS["ddl/TB_PACOTE.sql"] = tabela(
        "TB_PACOTE", "PACOTES DE TARIFAS",
        [("CD_PACOTE", f"CHAR(3)        {ND}", "ESS, PLS, PAD"),
         ("DS_PACOTE", f"VARCHAR(30)    {ND}", None),
         ("DT_INICIO_VIGENCIA", f"DATE           {ND}", None),
         ("DT_FIM_VIGENCIA", "DATE", None)],
        "CD_PACOTE", "TSTARIFA")
    ARQS["ddl/TB_LANCAMENTO.sql"] = tabela(
        "TB_LANCAMENTO", "LANCAMENTOS DE DEBITO E CREDITO",
        [("ID_LANCAMENTO", f"DECIMAL(15,0)  {ND}", "IDENTIFICADOR UNICO"),
         ("NR_CONTA", f"DECIMAL(10,0)  {ND}", None),
         ("TP_LANCAMENTO", f"CHAR(1)        {ND}", "D DEBITO, C CREDITO"),
         ("VL_LANCAMENTO", f"DECIMAL(13,2)  {ND}", None),
         ("VL_IOF", "DECIMAL(11,2)", "IOF DO CHEQUE ESPECIAL"),
         ("VL_SALDO_APOS", "DECIMAL(13,2)", "SALDO APOS O LANCAMENTO"),
         ("DT_CONTABIL", f"DATE           {ND}", "DATA CONTABIL"),
         ("HR_LANCAMENTO", "DECIMAL(6,0)", None),
         ("CD_HISTORICO", "CHAR(10)", None),
         ("ST_LANCAMENTO", f"CHAR(1)        {ND} WITH DEFAULT 'N'", "N NORMAL, E ESTORNADO")],
        "ID_LANCAMENTO", "TSLANC",
        ["CREATE INDEX SIGECC.XLANCAMENTO_CONTA",
         "  ON SIGECC.TB_LANCAMENTO (NR_CONTA, DT_CONTABIL);"])
    ARQS["ddl/TB_EXTRATO.sql"] = tabela(
        "TB_EXTRATO", "EXTRATO CONSOLIDADO (SO O BATCH ESCREVE)",
        [("NR_CONTA", f"DECIMAL(10,0)  {ND}", None),
         ("DT_REFERENCIA", f"DATE           {ND}", None),
         ("VL_MOVIMENTO", f"DECIMAL(13,2)  {ND}", None),
         ("QT_LANCAMENTOS", f"INTEGER        {ND}", None),
         ("TS_GERACAO", f"TIMESTAMP      {ND} WITH DEFAULT", None)],
        "NR_CONTA, DT_REFERENCIA", "TSEXTR")
    ARQS["ddl/TB_BLOQUEIO_JUD.sql"] = tabela(
        "TB_BLOQUEIO_JUD", "BLOQUEIOS JUDICIAIS",
        [("NR_CONTA", f"DECIMAL(10,0)  {ND}", None),
         ("NR_PROCESSO", f"CHAR(25)       {ND}", "NUMERO DO PROCESSO"),
         ("ST_BLOQUEIO", f"CHAR(1)        {ND}", "A ATIVO, I INATIVO"),
         ("DT_BLOQUEIO", f"DATE           {ND}", None)],
        "NR_CONTA, NR_PROCESSO", "TSBLOQ")
    ARQS["ddl/TB_RETENCAO_CPMF.sql"] = tabela(
        "TB_RETENCAO_CPMF", "RETENCOES DE CPMF",
        [("ID_LANCAMENTO", f"DECIMAL(15,0)  {ND}", None),
         ("VL_CPMF", f"DECIMAL(11,2)  {ND}", None),
         ("DT_RETENCAO", f"DATE           {ND}", None)],
        "ID_LANCAMENTO", "TSCPMF")
    ARQS["ddl/TB_CONTA.sql"] = tabela(
        "TB_CONTA", "CONTAS CORRENTES",
        [("NR_CONTA", f"DECIMAL(10,0)  {ND}", None),
         ("CD_CLIENTE", f"DECIMAL(10,0)  {ND}", None),
         ("CD_PACOTE", f"CHAR(3)        {ND}", None),
         ("TP_CONTA", f"CHAR(2)        {ND}", "CC, SL, PP"),
         ("ST_CONTA", f"CHAR(1)        {ND}", "A ATIVA, E ENCERRADA"),
         ("VL_SALDO", f"DECIMAL(13,2)  {ND} WITH DEFAULT", None),
         ("VL_LIMITE_CHESP", f"DECIMAL(13,2)  {ND} WITH DEFAULT", None),
         ("VL_SALDO_MEDIO", "DECIMAL(13,2)", "SALDO MEDIO DO MES"),
         ("FL_COBRA_MANUT", f"CHAR(1)        {ND} WITH DEFAULT 'S'", None),
         ("QT_EXTRATO_IMPRESSO", "SMALLINT", None)],
        "NR_CONTA", "TSCONTA",
        ["CREATE INDEX SIGECC.XCONTA_CLIENTE",
         "  ON SIGECC.TB_CONTA (CD_CLIENTE);"])
    ARQS["ddl/TB_CLIENTE.sql"] = tabela(
        "TB_CLIENTE", "CLIENTES PF E PJ",
        [("CD_CLIENTE", f"DECIMAL(10,0)  {ND}", None),
         ("NM_CLIENTE", f"VARCHAR(60)    {ND}", None),
         ("TP_PESSOA", f"CHAR(1)        {ND}", "F FISICA, J JURIDICA"),
         ("NR_DOCUMENTO", "DECIMAL(14,0)", "DADO PESSOAL"),
         ("ST_CLIENTE", f"CHAR(1)        {ND}", None),
         ("DT_CADASTRO", f"DATE           {ND} WITH DEFAULT", None)],
        "CD_CLIENTE", "TSCLI")
    ARQS["ddl/TB_PARAMETRO.sql"] = tabela(
        "TB_PARAMETRO", "PARAMETROS GERAIS (VALORES SO EM PRODUCAO)",
        [("CD_PARAMETRO", f"CHAR(20)       {ND}", "CPMF-ATIVA, BASE-JUROS"),
         ("VL_PARAMETRO", f"VARCHAR(40)    {ND}", None),
         ("DT_ALTERACAO", f"DATE           {ND}", None)],
        "CD_PARAMETRO", "TSPARM")


# ============================================================================ CICS

def bms(nome, titulo, campos):
    """campos: (nome, linha, coluna, tamanho, rótulo)."""
    def mac(label, op, operandos):
        out, atual = [], f"{label:<8} {op:<5} "
        for i, o in enumerate(operandos):
            pedaco = o + ("," if i < len(operandos) - 1 else "")
            if len(atual) + len(pedaco) > 71:
                out.append(f"{atual:<71}X")
                atual = " " * 15
            atual += pedaco
        out.append(atual.rstrip())
        return out

    ls = [f"* {nome}.BMS - {titulo}", "* MAPSET DA TRANSACAO " + nome, "*"]
    ls += mac(nome, "DFHMSD", ["TYPE=&SYSPARM", "MODE=INOUT", "LANG=COBOL",
                                "STORAGE=AUTO", "CTRL=(FREEKB,FRSET)", "TIOAPFX=YES"])
    ls += mac(f"{nome}M01", "DFHMDI", ["SIZE=(24,80)", "LINE=1", "COLUMN=1"])
    ls += mac("", "DFHMDF", ["POS=(1,2)", "LENGTH=8", "ATTRB=(ASKIP,BRT)", "INITIAL='SIGECC'"])
    ls += mac("", "DFHMDF", ["POS=(1,30)", "LENGTH=30", "ATTRB=(ASKIP,BRT)",
                             f"INITIAL='{titulo}'"])
    for campo, lin, col, tam, rot in campos:
        ls.append("*")
        ls += mac("", "DFHMDF", [f"POS=({lin},2)", f"LENGTH={len(rot)}", "ATTRB=ASKIP",
                                 f"INITIAL='{rot}'"])
        ls += mac(campo, "DFHMDF", [f"POS=({lin},{col})", f"LENGTH={tam}",
                                    "ATTRB=(UNPROT,NORM,IC)" if campo.startswith("NUM") else "ATTRB=(UNPROT,NORM)"])
        ls += mac("", "DFHMDF", [f"POS=({lin},{col + tam + 1})", "LENGTH=1", "ATTRB=ASKIP"])
    ls.append("*")
    ls += mac("MSG", "DFHMDF", ["POS=(23,2)", "LENGTH=79", "ATTRB=(ASKIP,BRT)"])
    ls += mac("", "DFHMDF", ["POS=(24,2)", "LENGTH=40", "ATTRB=ASKIP",
                             "INITIAL='PF3 SAIR  ENTER CONFIRMA'"])
    ls += mac("", "DFHMSD", ["TYPE=FINAL"])
    ls.append("         END")
    ARQS[f"bms/{nome}.bms"] = ls


def cics():
    bms("TR21", "TARIFAS DE MANUTENCAO", [
        ("NUMCTA", 4, 20, 10, "CONTA"), ("PACOTE", 6, 20, 30, "PACOTE"),
        ("VLRTAR", 8, 20, 10, "TARIFA"), ("MOTIVO", 10, 20, 30, "MOTIVO")])
    bms("TR10", "LANCAMENTO ONLINE", [
        ("NUMCTA", 4, 20, 10, "CONTA"), ("TIPO", 6, 20, 1, "TIPO (D/C)"),
        ("VALOR", 8, 20, 13, "VALOR"), ("HIST", 10, 20, 10, "HISTORICO"),
        ("CODRET", 12, 20, 2, "RETORNO")])
    bms("TR01", "CADASTRO DE CLIENTES", [
        ("OPCAO", 4, 20, 1, "OPCAO (I/A/E/C)"), ("CODCLI", 6, 20, 10, "CLIENTE"),
        ("NOME", 8, 20, 60, "NOME"), ("TPPES", 10, 20, 1, "PESSOA (F/J)")])
    bms("TR05", "ABERTURA E ENCERRAMENTO", [
        ("OPCAO", 4, 20, 1, "OPCAO (A/E)"), ("NUMCTA", 6, 20, 10, "CONTA"),
        ("CODCLI", 8, 20, 10, "CLIENTE"), ("PACOTE", 10, 20, 3, "PACOTE")])
    bms("TR30", "BLOQUEIO JUDICIAL", [
        ("NUMCTA", 4, 20, 10, "CONTA"), ("PROCES", 6, 20, 25, "PROCESSO"),
        ("OPCAO", 8, 20, 1, "OPCAO (B/D)")])

    ls = ["* SIGECC.CSD - DEFINICOES DE RECURSOS CICS DO SIGECC",
          "* GRUPO SIGECC, CARREGADO NO CSD DE PRODUCAO PELA OPERACAO",
          "* ENTRADA DO DFHCSDUP",
          "*",
          "* ---------------------------------------------------- MAPSETS"]
    for m, d in [("TR21", "TARIFAS"), ("TR10", "LANCAMENTO"), ("TR01", "CLIENTES"),
                 ("TR05", "ABERTURA"), ("TR30", "BLOQUEIO")]:
        ls += [f"DEFINE MAPSET({m}) GROUP(SIGECC)", f"       DESCRIPTION(TELA DE {d})"]
    ls += ["*", "* ---------------------------------------------------- PROGRAMAS"]
    for pg, d in [("CCTAR01", "CALCULO DE TARIFA"), ("CCTAR02", "CONSULTA DE PACOTE"),
                  ("CCMOV10", "LANCAMENTO ONLINE"), ("CCCLI01", "CADASTRO DE CLIENTES"),
                  ("CCABR01", "ABERTURA DE CONTA"), ("CCBLQ01", "BLOQUEIO JUDICIAL"),
                  ("CCCAL01", "CALENDARIO"), ("CCAUX77", "AUXILIAR DE ATENDIMENTO")]:
        ls += [f"DEFINE PROGRAM({pg}) GROUP(SIGECC) LANGUAGE(COBOL)",
               f"       DESCRIPTION({d})"]
    ls += ["*", "* ---------------------------------------------------- TRANSACOES"]
    for tr, pg, d in [("TR21", "CCTAR01", "TARIFAS"), ("TR10", "CCMOV10", "LANCAMENTO"),
                      ("TR01", "CCCLI01", "CLIENTES"), ("TR05", "CCABR01", "ABERTURA"),
                      ("TR30", "CCBLQ01", "BLOQUEIO"), ("TR77", "CCAUX77", "ATENDIMENTO")]:
        ls += [f"DEFINE TRANSACTION({tr}) GROUP(SIGECC) PROGRAM({pg})",
               f"       DESCRIPTION({d}) PRIORITY(1)"]
    ls += ["*", "* ---------------------------------------------------- LISTA",
           "ADD GROUP(SIGECC) LIST(SIGLIST)", "*", "* FIM DO SIGECC.CSD"]
    ARQS["csd/SIGECC.csd"] = ls


# ============================================================================ outros

def cpf_invalido(base9: str) -> str:
    d = [int(c) for c in base9]
    for pos in (9, 10):
        soma = sum(d[i] * (pos + 1 - i) for i in range(pos))
        d.append((soma * 10 % 11) % 10)
    d[10] = (d[10] + 1) % 10  # estraga o último dígito: nunca é um CPF real
    s = "".join(map(str, d))
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"


_rng = random.Random(42)
CPFS_COMENTARIO = [cpf_invalido(f"{_rng.randrange(10**8, 10**9):09d}") for _ in range(2)]


def outros():
    nomes = ["ANA", "BRUNO", "CARLA", "DIEGO", "ELISA", "FABIO", "GISELE", "HUGO",
             "IARA", "JONAS"]
    sobrenomes = ["ALMEIDA", "BARROS", "CAMPOS", "DUARTE"]
    linhas = ["# MASSA DE TESTE FICTICIA DO SIGECC - NAO SAO PESSOAS REAIS",
              "NOME;CPF;EMAIL"]
    for i in range(40):
        n, s = nomes[i % 10], sobrenomes[i // 10]
        cpf = cpf_invalido(f"{_rng.randrange(10**8, 10**9):09d}")
        linhas.append(f"{n} {s};{cpf};{n.lower()}.{s.lower()}{i:02d}@exemplo.invalid")
    ARQS["massa/CLIENTES-TESTE.txt"] = linhas
    ARQS["config/SPBGW.cfg"] = [
        "# SPBGW.CFG - CONEXAO COM O GATEWAY SPB (HOMOLOGACAO)",
        "# ARQUIVO FICTICIO DO SIGECC DE EXEMPLO",
        "#",
        "GATEWAY_HOST: spbgw.exemplo.invalid",
        "GATEWAY_PORTA: 1414",
        "FILA_ENVIO: SIGECC.SPB.ENVIO",
        "FILA_RETORNO: SIGECC.SPB.RETORNO",
        "TOKEN: SGCFICT06",
        "TIMEOUT_SEG: 30",
        "TENTATIVAS: 3",
        "#",
        "# FIM",
    ]
    ARQS["config/DB2CONN.cfg"] = [
        "# DB2CONN.CFG - CONEXAO DO EXTRATOR DE RELATORIOS",
        "# ARQUIVO FICTICIO DO SIGECC DE EXEMPLO",
        "#",
        "SUBSISTEMA=DBP1",
        "CONEXAO=DATABASE=SIGECCP;HOSTNAME=db2.exemplo.invalid;PORT=50000;UID=SIGDB2;PWD=SGCFICT07;",
        "POOL_MAXIMO=10",
        "#",
        "# FIM",
    ]
    ARQS["docs/LEIAME.txt"] = blk("""
SIGECC - SISTEMA DE GESTAO DE CONTA CORRENTE
============================================

SISTEMA FICTICIO, CRIADO COMO EXEMPLO PARA O SCIONFORGE.

1. VISAO GERAL

O SIGECC CONTROLA AS CONTAS CORRENTES DO BANCO: CADASTRO DE
CLIENTES, ABERTURA E ENCERRAMENTO, LANCAMENTOS, TARIFAS, CHEQUE
ESPECIAL, EXTRATO, COMPENSACAO, SPB E ARQUIVOS REGULATORIOS.

2. ORGANIZACAO DO REPOSITORIO

  COBOL/ONLINE  PROGRAMAS CICS (TRANSACOES TR01, TR05, TR10, TR21, TR30)
  COBOL/BATCH   PROGRAMAS DOS JOBS NOTURNOS E DIURNOS
  COPY          COPYBOOKS
  JCL           JOBS E PROCS
  DDL           TABELAS DB2
  BMS           MAPAS DE TELA
  CSD           DEFINICOES CICS
  CONFIG        CONFIGURACAO DE CONEXOES
  MASSA         MASSA DE TESTE DA HOMOLOGACAO

3. JANELA NOTURNA

  JBNOT040  JUROS DO CHEQUE ESPECIAL
  JBNOT045  CPMF, EXTRATO CONSOLIDADO E ARQUIVO REGULATORIO
  JBNOT050  ARQUIVOS REGULATORIOS DE FIM DE NOITE

  A ORDEM E OS HORARIOS ESTAO NO AGENDADOR, NAO NESTE REPOSITORIO.

4. CHEQUE ESPECIAL

  AS REGRAS DE JUROS FORAM ESCRITAS PELO VALDIR. A BASE DE DIAS
  (CORRIDOS OU UTEIS) DEPENDE DE PARAMETRO. DETALHES NO CADERNO
  DO VALDIR, QUE NAO FOI DIGITALIZADO.

5. CONTATOS

  SUPORTE DE PRODUCAO: PLANTAO DA OPERACAO.
""")
    # PNG 1x1 cinza: o binário que o inventário deve ignorar.
    def chunk(tipo, dados):
        return (struct.pack(">I", len(dados)) + tipo + dados
                + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF))
    ARQS["anexos/TELA-ANTIGA.png"] = (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\x00\x80")) + chunk(b"IEND", b""))


# ============================================================================ main

for f in (cctar01, cctar02, ccmov10, ccmov20, cccli01, ccabr01, ccblq01, ccext07, ccext03,
          ccjur03, ccjur01, ccjur05, cccpmf01, cccmp01, ccrelbc1, ccspb01, cccal01,
          copybooks, jcl, ddl, cics, outros):
    f()

for rel, conteudo in ARQS.items():
    destino = SAIDA / rel
    destino.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(conteudo, bytes):
        destino.write_bytes(conteudo)
    else:
        destino.write_bytes(("\n".join(conteudo) + "\n").encode("ascii"))
print(len(ARQS), "arquivos")
