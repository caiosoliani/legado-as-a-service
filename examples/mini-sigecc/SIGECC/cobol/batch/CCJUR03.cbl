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
       01 WS-CONTROLE.
          05 WS-PROGRAMA          PIC X(8)   VALUE 'CCJUR03'.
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
          05 WS-CONT-JUROS        PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-JUROS         PIC S9(11)V99 COMP-3 VALUE ZEROS.
          05 WS-CONT-DEVEDOR      PIC 9(6)   VALUE ZEROS.
          05 WS-TOT-DEVEDOR       PIC S9(11)V99 COMP-3 VALUE ZEROS.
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
      *--------------------------------------------------------*
      * CALCULO JUROS CH ESPECIAL - NAO MEXER (VALDIR)          *
      *--------------------------------------------------------*
       4000-CALC-JUROS-DIA.
           IF CTA-SALDO-FIM-DIA < ZEROS
              COMPUTE WS-SALDO-DEV = CTA-SALDO-FIM-DIA * -1
              DIVIDE CT-TAXA-MES BY WS-FATOR-DIAS
                 GIVING WS-TAXA-DIA ROUNDED
              COMPUTE WS-JUROS-DIA ROUNDED =
                      WS-SALDO-DEV * WS-TAXA-DIA
              ADD WS-JUROS-DIA TO CTA-JUROS-ACUM
           END-IF.
      * WS-FATOR-DIAS: VER CADERNO. 30 OU DU CONFORME PARAM
       4010-DEFINE-FATOR.
           IF PRM-BASE-JUROS = 'C'
              MOVE 30 TO WS-FATOR-DIAS
           ELSE
              CALL WS-PGM-CALEND USING WS-FATOR-DIAS
           END-IF.

       4100-CARENCIA-PLUS.
           IF CTA-PACOTE = 'PLS'
              AND WS-DIAS-NEGATIVO <= 10
              MOVE ZEROS TO WS-JUROS-DIA
           END-IF.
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

      *----------------------------------------------------------
      * ROTINAS AUXILIARES - NAO MEXER (VALDIR)
      *----------------------------------------------------------

       5000-VALIDA-JUROS.
           IF CTA-PACOTE = SPACES OR CTA-PACOTE = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'VALOR FORA DA FAIXA' TO WS-MSG
           END-IF.

       5090-DESCREVE-DEVEDOR.
           EVALUATE CTA-TIPO
              WHEN '01' MOVE 'ENCERRADA' TO WS-DESCRICAO
              WHEN '02' MOVE 'EM ANALISE' TO WS-DESCRICAO
              WHEN '03' MOVE 'PENDENTE' TO WS-DESCRICAO
              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO
           END-EVALUATE.

       5100-VALIDA-JUROS.
           IF CTA-AGENCIA = SPACES OR CTA-AGENCIA = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'CONTA INEXISTENTE' TO WS-MSG
           END-IF.

       5160-ACUMULA-DEVEDOR.
           ADD 1 TO WS-CONT-DEVEDOR
           ADD CTA-SALDO-FIM-DIA TO WS-TOT-DEVEDOR
           IF WS-CONT-DEVEDOR > 999990
              MOVE ZEROS TO WS-CONT-DEVEDOR
           END-IF.

       5210-ACUMULA-JUROS.
           ADD 1 TO WS-CONT-JUROS
           ADD CTA-SALDO TO WS-TOT-JUROS
           IF WS-CONT-JUROS > 999990
              MOVE ZEROS TO WS-CONT-JUROS
           END-IF.

       5250-VALIDA-DEVEDOR.
           IF CTA-AGENCIA = SPACES OR CTA-AGENCIA = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'LIMITE EXCEDIDO' TO WS-MSG
           END-IF.

       5330-LOG-JUROS.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR03 JUROS: ' WS-CONT-JUROS
           END-IF.

       5350-VALIDA-DEVEDOR.
           IF CTA-PACOTE = SPACES OR CTA-PACOTE = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       5430-LOG-JUROS.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR03 JUROS: ' WS-CONT-JUROS
           END-IF.

       5450-VALIDA-DEVEDOR.
           IF CTA-PACOTE = SPACES OR CTA-PACOTE = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'VALOR FORA DA FAIXA' TO WS-MSG
           END-IF.

       5530-LOG-JUROS.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR03 JUROS: ' WS-CONT-JUROS
           END-IF.

       5550-VALIDA-DEVEDOR.
           IF CTA-AGENCIA = SPACES OR CTA-AGENCIA = LOW-VALUES
              MOVE 'S' TO WS-ERRO
              MOVE 'SITUACAO INVALIDA' TO WS-MSG
           END-IF.

       5630-LOG-JUROS.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR03 JUROS: ' WS-CONT-JUROS
           END-IF.

       5670-CONFERE-DATA-DEVEDOR.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       5720-CONFERE-DATA-JUROS.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       5770-CONFERE-DATA-DEVEDOR.
           MOVE WS-DATA-HOJE TO WS-DATA-AUX
           IF WS-DATA-AUX-MES < 01 OR WS-DATA-AUX-MES > 12
              MOVE 'S' TO WS-ERRO
              MOVE 'DATA INVALIDA' TO WS-MSG
           END-IF.

       5810-ACUMULA-JUROS.
           ADD 1 TO WS-CONT-JUROS
           ADD CTA-JUROS-ACUM TO WS-TOT-JUROS
           IF WS-CONT-JUROS > 999990
              MOVE ZEROS TO WS-CONT-JUROS
           END-IF.

       5880-LOG-DEVEDOR.
           IF WS-MODO-DEBUG = 'S'
              DISPLAY 'CCJUR03 DEVEDOR: ' WS-CONT-DEVEDOR
           END-IF.

       5940-DESCREVE-JUROS.
           EVALUATE CTA-TIPO
              WHEN '01' MOVE 'SUSPENSA' TO WS-DESCRICAO
              WHEN '02' MOVE 'PENDENTE' TO WS-DESCRICAO
              WHEN '03' MOVE 'EM ANALISE' TO WS-DESCRICAO
              WHEN '04' MOVE 'CANCELADA' TO WS-DESCRICAO
              WHEN OTHER MOVE 'NAO INFORMADO' TO WS-DESCRICAO
           END-EVALUATE.

       5950-INICIALIZA-DEVEDOR.
           MOVE ZEROS TO WS-CONT-DEVEDOR
           MOVE ZEROS TO WS-TOT-DEVEDOR
           MOVE SPACES TO WS-MSG
           MOVE SPACES TO WS-DESCRICAO
           MOVE 'N' TO WS-ERRO
           INITIALIZE WS-DATA-AUX
           MOVE ZEROS TO WS-CONT-JUROS.
