      *----------------------------------------------------------
      * CPTARIF - PARAMETROS DE TARIFA DE PACOTE
      * SISTEMA SIGECC - CONTA CORRENTE
      * VALORES EM REAIS. ALTERAR SOMENTE COM AUTORIZACAO
      * DA AREA DE PRODUTOS.
      * HISTORICO: 03/1998 VALDIR - PACOTE ESSENCIAL
      *            01/2003 VALDIR - NOVOS VALORES
      *----------------------------------------------------------
      *
       01 CT-PARAM-TARIFA.
          05 CT-LIM-ISENCAO     PIC 9(7)V99 VALUE 5000.00.
          05 CT-TAR-ESS         PIC 9(3)V99 VALUE 18.90.
          05 CT-TAR-PLS         PIC 9(3)V99 VALUE 32.50.
          05 CT-TAR-AVULSO-EXT  PIC 9(3)V99 VALUE 3.90.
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
