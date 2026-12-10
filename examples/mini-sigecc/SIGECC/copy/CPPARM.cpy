      *----------------------------------------------------------
      * CPPARM - PARAMETROS GERAIS DO SIGECC
      * OS VALORES VEM DE TB_PARAMETRO EM TEMPO DE EXECUCAO.
      * NAO HA VALOR PADRAO AQUI DE PROPOSITO.
      *----------------------------------------------------------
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
