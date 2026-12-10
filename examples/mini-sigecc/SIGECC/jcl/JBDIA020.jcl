//JBDIA020 JOB (CC,0020),'COMPENSACAO',CLASS=B,MSGCLASS=X,
//             NOTIFY=&SYSUID
//*------------------------------------------------------------
//* JBDIA020 - COMPENSACAO DE CHEQUES
//* RODA APOS A CHEGADA DO ARQUIVO DA CAMARA (VER AGENDADOR)
//*------------------------------------------------------------
//STEP010  EXEC PGM=CCCMP01
//STEPLIB  DD DSN=SIGECC.PROD.LOADLIB,DISP=SHR
//CAMARA   DD DSN=SIGECC.CAMARA.RECEBIDO,DISP=SHR
//SYSOUT   DD SYSOUT=*
//SYSIN    DD *
  DB2SSID=DBP1 USER=SIGCOMP PASSWORD=SGCFICT01
/*
//*
//*------------------------------------------------------------
//* HISTORICO
//* 04/1993 J.MORAES  CRIACAO DO JOB
//* 10/1996 R.TAVARES DEVOLUCOES
//*------------------------------------------------------------
//*
//* DEVOLUCOES SAO TRATADAS NO PROPRIO CCCMP01.
//*
//* FIM DO JBDIA020
