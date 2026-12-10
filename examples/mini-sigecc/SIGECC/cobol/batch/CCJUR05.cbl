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
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE 'CCJUR05'.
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
          05 WS-CONT-IOF          PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-IOF           PIC S9(11)V99 COMP-3 VALUE ZEROS.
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
      *
       5000-CALC-IOF.
           COMPUTE WS-IOF-DIA ROUNDED =
                   WS-SALDO-DEV * 0.000082
           IF WS-PRIMEIRO-DIA-DEVEDOR = 'S'
              COMPUTE WS-IOF-ADIC ROUNDED =
                      WS-SALDO-DEV * 0.0038
           END-IF
           ADD WS-IOF-DIA WS-IOF-ADIC TO CTA-IOF-ACUM.
       5100-ATUALIZA-LANCAMENTO.
           EXEC SQL
              UPDATE TB_LANCAMENTO
                 SET VL_IOF = :CTA-IOF-ACUM
               WHERE NR_CONTA = :CTA-NUMERO
                 AND CD_HISTORICO = 'JUROS'
                 AND DT_CONTABIL = CURRENT DATE
           END-EXEC.

       5130-LOG-IOF.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR05 IOF: ' WS-CONT-IOF
           END-IF.

       5180-LOG-IOF.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR05 IOF: ' WS-CONT-IOF
           END-IF.

       5230-LOG-IOF.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR05 IOF: ' WS-CONT-IOF
           END-IF.

       5270-CONFERE-DATA-IOF.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       5310-ACUMULA-IOF.
           ADD 1 TO WS-CONT-IOF
           ADD CTA-JUROS-ACUM TO WS-TOT-IOF
           IF WS-CONT-IOF > 999990
              MOVE ZEROS TO WS-CONT-IOF
           END-IF.

       5350-INICIALIZA-IOF.
           MOVE ZEROS TO WS-CONT-IOF
           MOVE ZEROS TO WS-TOT-IOF
           MOVE SPACES TO WS-MSG.
      *----------------------------------------------------------
      * ALTERADO A.SOUZA 01/2022 - LOG DO IOF CALCULADO
      *----------------------------------------------------------
       5200-LOG-IOF.
           IF WS-IOF-DIA > ZEROS
              DISPLAY 'CCJUR05 IOF ' CTA-NUMERO ' ' WS-IOF-DIA
           END-IF.

       5360-INICIALIZA-IOF.
           MOVE ZEROS TO WS-CONT-IOF
           MOVE ZEROS TO WS-TOT-IOF
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-DATA-HOJE.
