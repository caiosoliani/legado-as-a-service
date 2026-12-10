      *----------------------------------------------------------
      * CPCONTA - REGISTRO DE CONTA CORRENTE
      * ESPELHO DE TB_CONTA E CAMPOS CALCULADOS
      *----------------------------------------------------------
       01 REG-CONTA.
          05 CTA-NUMERO           PIC 9(10).
          05 CTA-AGENCIA          PIC 9(4).
          05 CTA-CD-CLIENTE       PIC 9(10).
      *    TIPO DE CONTA: CC CORRENTE, SL SALARIO, PP POUPANCA
          05 CTA-TIPO             PIC X(2).
             88 CTA-CORRENTE               VALUE 'CC'.
             88 CTA-SALARIO                VALUE 'SL'.
             88 CTA-POUPANCA               VALUE 'PP'.
      *    PACOTE DE TARIFAS: ESS ESSENCIAL, PLS PLUS, PAD PADRAO
          05 CTA-PACOTE           PIC X(3).
          05 CTA-SITUACAO         PIC X.
             88 CTA-ATIVA                  VALUE 'A'.
             88 CTA-ENCERRADA              VALUE 'E'.
             88 CTA-BLOQUEADA              VALUE 'B'.
          05 CTA-DT-ABERTURA      PIC 9(8).
          05 CTA-DT-ENCERRAMENTO  PIC 9(8).
      *    SALDOS E LIMITES
          05 CTA-SALDO            PIC S9(11)V99 COMP-3.
          05 CTA-SALDO-FIM-DIA    PIC S9(11)V99 COMP-3.
          05 CTA-LIMITE-CHESP     PIC S9(11)V99 COMP-3.
          05 CTA-SALDO-MEDIO      PIC S9(11)V99 COMP-3.
      *    ACUMULADORES DO CHEQUE ESPECIAL
          05 CTA-JUROS-ACUM       PIC S9(9)V99  COMP-3.
          05 CTA-IOF-ACUM         PIC S9(9)V99  COMP-3.
          05 CTA-DIAS-DEVEDOR     PIC 9(3).
      *    CONTROLE
          05 CTA-DT-ULT-MOV       PIC 9(8).
          05 CTA-HR-ULT-MOV       PIC 9(6).
          05 CTA-USUARIO-ALT      PIC X(8).
          05 FILLER               PIC X(20).
      *
      * FIM DO CPCONTA
