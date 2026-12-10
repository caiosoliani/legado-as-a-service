//JBDIA010 JOB (CC,0010),'SPB DIURNO',CLASS=B,MSGCLASS=X,
//             USER=SIGSPB,PASSWORD=SGCFICT05,
//             NOTIFY=&SYSUID
//*------------------------------------------------------------
//* JBDIA010 - TEDS RECEBIDAS DO SPB
//* RODA DE HORA EM HORA DAS 08H AS 17H (VER AGENDADOR)
//*------------------------------------------------------------
//STEP010  EXEC PGM=CCSPB01
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//MSGSPB   DD DSN=SIGECC.SPB.RECEBIDAS,DISP=SHR
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1
/*
//*
//*------------------------------------------------------------
//* HISTORICO
//* 08/2002 M.LIMA    CRIACAO DO JOB
//* 11/2021 A.SOUZA   NOVOS CODIGOS DE MENSAGEM
//*------------------------------------------------------------
//*
//* EM CASO DE ABEND, NAO REPROCESSAR SEM CONCILIAR COM O SPB.
//* AS MENSAGENS JA LANCADAS FICAM MARCADAS NO ARQUIVO.
//*
//* FIM DO JBDIA010
