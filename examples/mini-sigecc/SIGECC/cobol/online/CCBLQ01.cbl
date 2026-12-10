       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCBLQ01.
       AUTHOR. VALDIR.
       INSTALLATION. SIGECC - CONTA CORRENTE.
       DATE-WRITTEN. 02/1999.
       DATE-COMPILED.
      *----------------------------------------------------------
      * CCBLQ01 - REGISTRO DE BLOQUEIO JUDICIAL
      * TRANSACAO TR30 (ONLINE CICS)
      *
      * HISTORICO
      * 02/1999 VALDIR    VERSAO INICIAL
      * 09/2007 P.ALVES   DESBLOQUEIO PARCIAL
      *----------------------------------------------------------
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BLOQUEIO.
          05 WS-NR-PROCESSO       PIC X(25).
          05 WS-OPCAO             PIC X.
       COPY CPCONTA.
           EXEC SQL INCLUDE SQLCA END-EXEC.
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE 'CCBLQ01'.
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
          05 WS-CONT-ORDEM        PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-ORDEM         PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-VARA         PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-VARA          PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-DESBLOQUEIO  PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-DESBLOQUEIO   PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-PRAZO        PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-PRAZO         PIC S9(11)V99 COMP-3 VALUE ZEROS.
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

       3040-LOG-ORDEM.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCBLQ01 ORDEM: ' WS-CONT-ORDEM
           END-IF.

       3060-INICIALIZA-VARA.
           MOVE ZEROS TO WS-CONT-VARA
           MOVE ZEROS TO WS-TOT-VARA
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-CONT-ORDEM.
      *----------------------------------------------------------
      * ALTERADO P.ALVES 09/2007 - DESBLOQUEIO PARCIAL
      *----------------------------------------------------------

       3110-DESCREVE-DESBLOQUEIO.
           EVALUATE CTA-AGENCIA
              WHEN '01' MOVE 'VENCIDA' TO WS-DESCRICAO
              WHEN '02' MOVE 'LIBERADA' TO WS-DESCRICAO
              WHEN '03' MOVE 'ENCERRADA' TO WS-DESCRICAO
              WHEN '04' MOVE 'BLOQUEADA' TO WS-DESCRICAO
              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO
           END-EVALUATE.

       3140-CONFERE-DATA-PRAZO.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3180-ACUMULA-ORDEM.
           ADD 1 TO WS-CONT-ORDEM
           ADD CTA-JUROS-ACUM TO WS-TOT-ORDEM
           IF WS-CONT-ORDEM > 999990
              MOVE ZEROS TO WS-CONT-ORDEM
           END-IF.

       3230-ACUMULA-VARA.
           ADD 1 TO WS-CONT-VARA
           ADD CTA-SALDO-FIM-DIA TO WS-TOT-VARA
           IF WS-CONT-VARA > 999990
              MOVE ZEROS TO WS-CONT-VARA
           END-IF.

       3300-LOG-DESBLOQUEIO.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCBLQ01 DESBLOQUEIO: ' WS-CONT-DESBLOQUEIO
           END-IF.

       3330-ACUMULA-PRAZO.
           ADD 1 TO WS-CONT-PRAZO
           ADD CTA-SALDO TO WS-TOT-PRAZO
           IF WS-CONT-PRAZO > 999990
              MOVE ZEROS TO WS-CONT-PRAZO
           END-IF.

       3400-LOG-ORDEM.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCBLQ01 ORDEM: ' WS-CONT-ORDEM
           END-IF.

       3440-CONFERE-DATA-VARA.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3500-LOG-DESBLOQUEIO.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCBLQ01 DESBLOQUEIO: ' WS-CONT-DESBLOQUEIO
           END-IF.

       3530-ACUMULA-PRAZO.
           ADD 1 TO WS-CONT-PRAZO
           ADD CTA-JUROS-ACUM TO WS-TOT-PRAZO
           IF WS-CONT-PRAZO > 999990
              MOVE ZEROS TO WS-CONT-PRAZO
           END-IF.

       3580-ACUMULA-ORDEM.
           ADD 1 TO WS-CONT-ORDEM
           ADD CTA-LIMITE-CHESP TO WS-TOT-ORDEM
           IF WS-CONT-ORDEM > 999990
              MOVE ZEROS TO WS-CONT-ORDEM
           END-IF.

       3630-ACUMULA-VARA.
           ADD 1 TO WS-CONT-VARA
           ADD CTA-SALDO-FIM-DIA TO WS-TOT-VARA
           IF WS-CONT-VARA > 999990
              MOVE ZEROS TO WS-CONT-VARA
           END-IF.

       3670-VALIDA-DESBLOQUEIO.
           IF CTA-AGENCIA = SPACES OR CTA-AGENCIA = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'SITUACAO INVALIDA' TO WS-MSG
           END-IF.

       3750-LOG-PRAZO.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCBLQ01 PRAZO: ' WS-CONT-PRAZO
           END-IF.

       3770-INICIALIZA-ORDEM.
           MOVE ZEROS TO WS-CONT-ORDEM
           MOVE ZEROS TO WS-TOT-ORDEM
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO.
