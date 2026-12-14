#!/usr/bin/env bash
# Trava de produção: falha se algum card do intervalo base..head não estiver
# em Aprovado (ou Finalizado, se já foi publicada antes).
# Uso: conferir-aprovados.sh <base> <head>
# PROJECT_TOKEN (github-projects), se definido, é usado só para ler o quadro.
set -euo pipefail
dir="$(dirname "$0")"
issues=$("$dir/issues-da-release.sh" "$@")
if [ -z "$issues" ]; then echo "::warning::Nenhum card neste intervalo: nada a conferir no quadro."; exit 0; fi
blocked=0
for n in $issues; do
  column=$(GH_TOKEN="${PROJECT_TOKEN:-${GH_TOKEN:-}}" "$dir/kanban-mover.sh" --status "$n")
  case "$column" in
    Aprovado | Finalizado) echo "Card $n: $column." ;;
    *) echo "::error::Card $n está em '$column': sem aprovação não vai para produção."; blocked=1 ;;
  esac
done
exit "$blocked"
