       IDENTIFICATION DIVISION.
       PROGRAM-ID. CCSPB01.
       AUTHOR. M.LIMA.
       INSTALLATION. SIGECC - CONTA CORRENTE.
       DATE-WRITTEN. 08/2002.
       DATE-COMPILED.
      *----------------------------------------------------------
      * CCSPB01 - MENSAGERIA SPB - TED RECEBIDA
      * JOB JBDIA010
      *
      * HISTORICO
      * 08/2002 M.LIMA    VERSAO INICIAL
      * 11/2021 A.SOUZA   NOVOS CODIGOS DE MENSAGEM
      *----------------------------------------------------------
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
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE 'CCSPB01'.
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
          05 WS-CONT-TED          PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-TED           PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-MENSAGEM     PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-MENSAGEM      PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-RETORNO      PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-RETORNO       PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-CONCILIA     PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-CONCILIA      PIC S9(11)V99 COMP-3 VALUE ZEROS.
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

       3040-LOG-TED.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCSPB01 TED: ' WS-CONT-TED
           END-IF.

       3080-CONFERE-DATA-MENSAGEM.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3130-CONFERE-DATA-RETORNO.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3190-LOG-CONCILIA.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCSPB01 CONCILIA: ' WS-CONT-CONCILIA
           END-IF.

       3240-LOG-TED.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCSPB01 TED: ' WS-CONT-TED
           END-IF.

       3260-VALIDA-MENSAGEM.
           IF CTA-SITUACAO = SPACES OR CTA-SITUACAO = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'LIMITE EXCEDIDO' TO WS-MSG
           END-IF.

       3330-CONFERE-DATA-RETORNO.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3380-CONFERE-DATA-CONCILIA.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3410-VALIDA-TED.
           IF CTA-SITUACAO = SPACES OR CTA-SITUACAO = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'CAMPO OBRIGATORIO' TO WS-MSG
           END-IF.

       3480-CONFERE-DATA-MENSAGEM.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3530-CONFERE-DATA-RETORNO.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3560-INICIALIZA-CONCILIA.
           MOVE ZEROS TO WS-CONT-CONCILIA
           MOVE ZEROS TO WS-TOT-CONCILIA
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO.
      *----------------------------------------------------------
      * ALTERADO A.SOUZA 11/2021 - NOVOS CODIGOS DE MENSAGEM
      *----------------------------------------------------------

       3570-VALIDA-TED.
           IF CTA-AGENCIA = SPACES OR CTA-AGENCIA = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'REGISTRO DUPLICADO' TO WS-MSG
           END-IF.

       3630-ACUMULA-MENSAGEM.
           ADD 1 TO WS-CONT-MENSAGEM
           ADD SPB-VALOR TO WS-TOT-MENSAGEM
           IF WS-CONT-MENSAGEM > 999990
              MOVE ZEROS TO WS-CONT-MENSAGEM
           END-IF.

       3710-DESCREVE-RETORNO.
           EVALUATE CTA-TIPO
              WHEN '01' MOVE 'REGULAR' TO WS-DESCRICAO
              WHEN '02' MOVE 'VENCIDA' TO WS-DESCRICAO
              WHEN '03' MOVE 'PENDENTE' TO WS-DESCRICAO
              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO
           END-EVALUATE.

       3740-CONFERE-DATA-CONCILIA.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       3810-DESCREVE-TED.
           EVALUATE CTA-SITUACAO
              WHEN '01' MOVE 'ATIVA' TO WS-DESCRICAO
              WHEN '02' MOVE 'CANCELADA' TO WS-DESCRICAO
              WHEN '03' MOVE 'BLOQUEADA' TO WS-DESCRICAO
              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO
           END-EVALUATE.

       3850-LOG-MENSAGEM.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCSPB01 MENSAGEM: ' WS-CONT-MENSAGEM
           END-IF.

       3870-INICIALIZA-RETORNO.
           MOVE ZEROS TO WS-CONT-RETORNO
           MOVE ZEROS TO WS-TOT-RETORNO
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO.
