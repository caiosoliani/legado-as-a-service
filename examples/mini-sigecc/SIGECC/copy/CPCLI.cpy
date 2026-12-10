      *----------------------------------------------------------
      * CPCLI - REGISTRO DE CLIENTE
      * DOCUMENTO GUARDADO SEM MASCARA; EXIBIR SO MASCARADO
      *----------------------------------------------------------
       01 REG-CLIENTE.
          05 CLI-CODIGO           PIC 9(10).
          05 CLI-NOME             PIC X(60).
      *    TIPO DE PESSOA: F FISICA, J JURIDICA
          05 CLI-TIPO-PESSOA      PIC X.
             88 CLI-PF                     VALUE 'F'.
             88 CLI-PJ                     VALUE 'J'.
          05 CLI-DOCUMENTO        PIC 9(14).
          05 CLI-DT-NASCIMENTO    PIC 9(8).
          05 CLI-RENDA            PIC S9(9)V99 COMP-3.
          05 CLI-SITUACAO         PIC X.
      *    ENDERECO ESTRUTURADO (05/2011)
          05 CLI-ENDERECO.
             10 CLI-LOGRADOURO    PIC X(60).
             10 CLI-NUMERO        PIC X(10).
             10 CLI-CIDADE        PIC X(40).
             10 CLI-UF            PIC X(2).
             10 CLI-CEP           PIC 9(8).
          05 FILLER               PIC X(20).
      *
      * FIM DO CPCLI
