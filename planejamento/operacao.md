# Operação do Scionforge

Como colocar no ar, publicar, voltar atrás e preparar uma apresentação.

## 1. Primeira configuração

Faça uma vez, nesta ordem, com o `render.yaml` já na `main`. Digite os segredos só nos sites: nunca no chat, em arquivos ou em prints.

1. **Neon:** crie o projeto com Postgres 17, na região US East (N. Virginia). Copie a URL de conexão com a opção *connection pooling* **desligada**.
2. **Render, serviço:** em *New > Blueprint*, escolha este repositório. Preencha:
   - `DATABASE_URL`: a URL do Neon;
   - `ACESSO_USUARIO`: um nome sem dois-pontos, por exemplo `grupo`;
   - `ACESSO_SENHA`: uma senha longa, criada por um gerenciador de senhas.
3. **Render, Blueprint:** em *Settings*, mude *Auto Sync* para **No**. Sem isso, uma mudança no `render.yaml` poderia publicar sem esperar o CI.
4. **Render, serviço `scionforge`:** copie a URL pública e, em *Settings*, o *Deploy Hook*. Trate o hook como senha: quem o tem consegue publicar.
5. **GitHub:** em *Settings > Secrets and variables > Actions*, cadastre:

| Aba | Nome | Valor |
|---|---|---|
| Secrets | `DATABASE_URL` | A mesma URL do Neon |
| Secrets | `RENDER_DEPLOY_HOOK` | O Deploy Hook |
| Variables | `APP_URL` | A URL pública, começando com `https://` |

6. **GitHub:** em *Actions*, abra a última execução da `main` e clique em *Re-run all jobs*. O job **Publicar** deve terminar com "No ar".
7. **Conferência:** abra a URL pública, entre com a senha e depois abra `/health/banco`. O esperado é `{"status":"ok"}`.

## 2. Publicar uma mudança

Faça o merge do PR na `main`. O GitHub repete o CI, migra o banco, publica e espera `/health` mostrar o commit novo. Se uma etapa falhar, as seguintes não rodam e a versão anterior continua no ar.

## 3. Voltar à versão anterior

1. No Render, abra o serviço, escolha uma publicação anterior que funcionou e clique em **Rollback**.
2. Abra `/health` e confira o commit em `versao`.
3. Corrija o problema em um PR. **O próximo merge publica a `main` inteira**, então não mescle outra coisa antes da correção.

O banco não volta junto. Por isso as migrações só acrescentam: a versão antiga precisa funcionar com o banco novo. Se o Render já tiver descartado a publicação antiga, reverta o PR pelo GitHub, mantendo os arquivos de `migrations/versions/`.

## 4. Backup

Até a Fase 1 não há dados no banco. Depois, antes de cada apresentação, crie um *branch* no Neon a partir do principal: ele guarda uma cópia daquele momento. O backup fora do Neon, com `pg_dump`, entra na Fase 1.

## 5. Antes de uma apresentação

1. Com 10 minutos de antecedência, abra a URL pública. O servidor gratuito dorme após 15 minutos sem uso e leva cerca de 1 minuto para acordar.
2. Entre com a senha e abra `/health/banco`, para acordar também o Neon.
3. Deixe a aba aberta e recarregue a cada 10 minutos até começar.
4. Tenha o app rodando no notebook como reserva. O GitHub Pages está fora do ar.

## 6. Quando algo falha

| Sintoma | O que verificar |
|---|---|
| Job **Publicar** pulou as etapas | Faltam os segredos da seção 1, passo 5 |
| "Falta configurar ..." no job | O segredo citado não foi cadastrado |
| "Variáveis obrigatórias ausentes" no log do Render | Variáveis do serviço, em *Environment* |
| `/health/banco` responde 503 | Se o Neon está ativo e se a `DATABASE_URL` do Render está certa |
| O commit não aparece em `/health` | Log da publicação no Render e o valor de `APP_URL` |
| Senha vazou | Troque `ACESSO_SENHA` no Render e salve publicando de novo |
