#!/usr/bin/env bash
# Envia um aviso no WhatsApp pelo WAHA (https://waha.devlike.pro).
# Uso: avisar-whatsapp.sh [--dry-run] "texto"
# Variáveis: WAHA_URL, WAHA_API_KEY, WAHA_SESSION (padrão: default) e WAHA_TO: número com DDI
# ou o chatId pronto (ex.: 5511999999999@c.us), que alguns números brasileiros exigem.
# Sai sempre com 0: o aviso nunca derruba quem chamou.
set -uo pipefail
give_up() { printf '::warning::Aviso no WhatsApp não enviado: %s\n' "$*"; exit 0; }
dry=0
if [ "${1:-}" = --dry-run ]; then dry=1; shift; fi
message="${1:-}"
[ -n "$message" ] || give_up "faltou o texto."
if [ "$dry" = 1 ]; then printf 'DRY-RUN, nada enviado:\n%s\n' "$message"; exit 0; fi
[ -n "${WAHA_URL:-}" ] && [ -n "${WAHA_API_KEY:-}" ] && [ -n "${WAHA_TO:-}" ] \
  || give_up "faltam WAHA_URL, WAHA_API_KEY ou WAHA_TO."
if [[ "$WAHA_TO" == *@* ]]; then chat="$WAHA_TO"; else chat="${WAHA_TO//[^0-9]/}@c.us"; fi
code="$(jq -n --arg s "${WAHA_SESSION:-default}" --arg c "$chat" --arg t "$message" \
    '{session: $s, chatId: $c, text: $t}' \
  | curl -sS --max-time 15 -o /dev/null -w '%{http_code}' \
    -H 'Content-Type: application/json' \
    -H @<(printf 'X-Api-Key: %s\n' "$WAHA_API_KEY") \
    --data-binary @- "${WAHA_URL%/}/api/sendText" 2> /dev/null)" \
  || give_up "a chamada falhou (o WAHA está acessível deste runner?)."
[[ "$code" == 2?? ]] || give_up "o WAHA respondeu HTTP $code."
echo "Aviso aceito pelo WAHA."
