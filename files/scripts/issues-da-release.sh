#!/usr/bin/env bash
# Lista os cards que entram numa publicação: PRs de branch de card (issue-NN ou limp-NN)
# mesclados em alpha cujo commit de merge está no intervalo base..head.
# Uso: issues-da-release.sh <base> <head>     ex.: issues-da-release.sh origin/main origin/alpha
# Precisa do histórico completo (fetch-depth: 0), de REPO e do gh autenticado.
set -euo pipefail
# shellcheck source=scripts/comboio.sh
source "$(dirname "$0")/comboio.sh"
[ $# -eq 2 ] || { echo "Uso: $0 <base> <head>" >&2; exit 2; }
[ -n "${REPO:-}" ] || { echo "::error::Falta REPO (OWNER/REPO)." >&2; exit 2; }
commits=$(git rev-list "$1..$2")
prs=$(gh pr list --repo "$REPO" --base alpha --state merged --limit 500 \
  --json headRefName,mergeCommit -q '.[] | "\(.mergeCommit.oid) \(.headRefName)"')
while read -r oid branch; do
  n=$(card_da_branch "$branch")
  [ -n "$n" ] || continue
  if grep -qxF "$oid" <<<"$commits"; then echo "$n"; fi
done <<<"$prs" | sort -u
