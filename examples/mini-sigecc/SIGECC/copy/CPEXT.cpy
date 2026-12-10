      *----------------------------------------------------------
      * CPEXT - CONTROLE DE EXTRATO
      *----------------------------------------------------------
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
