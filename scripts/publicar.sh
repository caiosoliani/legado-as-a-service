#!/usr/bin/env bash
# Publica um commit no Render e espera até /health mostrar esse commit.
# Uso: RENDER_DEPLOY_HOOK=... APP_URL=... scripts/publicar.sh <sha>
set -euo pipefail

sha="$1"
tentativas="${TENTATIVAS:-90}"
intervalo="${INTERVALO:-10}"

curl -sSf -o /dev/null --max-time 60 "${RENDER_DEPLOY_HOOK}&ref=${sha}"
echo "Publicação de ${sha} pedida ao Render."

for ((i = 1; i <= tentativas; i++)); do
  resposta="$(curl -sf --max-time 90 "${APP_URL%/}/health" || true)"
  if [[ "$resposta" == *"\"versao\":\"${sha}\""* ]]; then
    echo "No ar: ${sha}"
    exit 0
  fi
  sleep "$intervalo"
done

echo "::error::O commit ${sha} não apareceu em /health. Veja os logs no Render."
exit 1
