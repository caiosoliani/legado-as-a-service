       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCCAL01.
       AUTHOR. VALDIR.
       INSTALLATION. SIGECC - CONTA CORRENTE.
       DATE-WRITTEN. 03/1992.
       DATE-COMPILED.
      *----------------------------------------------------------
      * CCCAL01 - CALENDARIO DE DIAS UTEIS
      *
      * HISTORICO
      * 03/1992 VALDIR    VERSAO INICIAL
      * 12/1995 R.TAVARES TABELA DE FERIADOS MOVEIS
      *----------------------------------------------------------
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
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE 'CCCAL01'.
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
          05 WS-CONT-FERIADO      PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-FERIADO       PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-FIMSEMANA    PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-FIMSEMANA     PIC S9(11)V99 COMP-3 VALUE ZEROS.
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

       3050-DESCREVE-FERIADO.
           EVALUATE WS-DIA-SEMANA
              WHEN '01' MOVE 'VENCIDA' TO WS-DESCRICAO
              WHEN '02' MOVE 'EM ANALISE' TO WS-DESCRICAO
              WHEN '03' MOVE 'PENDENTE' TO WS-DESCRICAO
              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO
           END-EVALUATE.

       3070-ACUMULA-FIMSEMANA.
           ADD 1 TO WS-CONT-FIMSEMANA
           ADD WS-DATA-HOJE TO WS-TOT-FIMSEMANA
           IF WS-CONT-FIMSEMANA > 999990
              MOVE ZEROS TO WS-CONT-FIMSEMANA
           END-IF.

       3110-INICIALIZA-FERIADO.
           MOVE ZEROS TO WS-CONT-FERIADO
           MOVE ZEROS TO WS-TOT-FERIADO
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-CONT-FIMSEMANA.
      *----------------------------------------------------------
      * ALTERADO R.TAVARES 12/1995 - TABELA DE FERIADOS MOVEIS
      *----------------------------------------------------------

       3150-LOG-FIMSEMANA.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCCAL01 FIMSEMANA: ' WS-CONT-FIMSEMANA
           END-IF.

       3190-CONFERE-DATA-FERIADO.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3250-LOG-FIMSEMANA.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCCAL01 FIMSEMANA: ' WS-CONT-FIMSEMANA
           END-IF.

       3270-INICIALIZA-FERIADO.
           MOVE ZEROS TO WS-CONT-FERIADO
           MOVE ZEROS TO WS-TOT-FERIADO
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-CONT-FIMSEMANA
           MOVE ZEROS TO WS-TOT-FIMSEMANA.
