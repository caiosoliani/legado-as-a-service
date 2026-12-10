       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCEXT03.
       AUTHOR. R.TAVARES.
       INSTALLATION. SIGECC - CONTA CORRENTE.
       DATE-WRITTEN. 05/1996.
       DATE-COMPILED.
      *----------------------------------------------------------
      * CCEXT03 - EXTRATO MENSAL (VERSAO ANTIGA)
      *
      * HISTORICO
      * 05/1996 R.TAVARES VERSAO INICIAL
      * 12/1999 J.MORAES  ULTIMA ALTERACAO
      *----------------------------------------------------------
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-LINHA                PIC X(80).
       01 WS-VALOR                PIC S9(11)V99 COMP-3.
       COPY CPEXT.
           EXEC SQL INCLUDE SQLCA END-EXEC.
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE 'CCEXT03'.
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
          05 WS-CONT-EXTRATO      PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-EXTRATO       PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-LINHA        PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-LINHA         PIC S9(11)V99 COMP-3 VALUE ZEROS.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           EXEC SQL
              SELECT SUM(VL_LANCAMENTO) INTO :WS-VALOR
                FROM TB_LANCAMENTO
               WHERE NR_CONTA = :EXT-CONTA
           END-EXEC
           DISPLAY 'EXTRATO ' EXT-CONTA ' ' WS-VALOR
           GOBACK.

       3020-ACUMULA-EXTRATO.
           ADD 1 TO WS-CONT-EXTRATO
           ADD EXT-QTD-IMPRESSO-MES TO WS-TOT-EXTRATO
           IF WS-CONT-EXTRATO > 999990
              MOVE ZEROS TO WS-CONT-EXTRATO
           END-IF.

       3060-INICIALIZA-LINHA.
           MOVE ZEROS TO WS-CONT-LINHA
           MOVE ZEROS TO WS-TOT-LINHA
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-CONT-EXTRATO
           MOVE ZEROS TO WS-TOT-EXTRATO.
      *----------------------------------------------------------
      * ALTERADO J.MORAES 12/1999 - ULTIMA ALTERACAO
      *----------------------------------------------------------

       3070-VALIDA-EXTRATO.
           IF WS-LINHA = SPACES OR WS-LINHA = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'CAMPO OBRIGATORIO' TO WS-MSG
           END-IF.

       3120-INICIALIZA-LINHA.
           MOVE ZEROS TO WS-CONT-LINHA
           MOVE ZEROS TO WS-TOT-LINHA
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-CONT-EXTRATO.
