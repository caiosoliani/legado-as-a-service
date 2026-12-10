      *----------------------------------------------------------
      * CPLANC - REGISTRO DE LANCAMENTO
      * USADO COMO AREA DE TRABALHO E COMO REGISTRO DE ARQUIVO
      *----------------------------------------------------------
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
