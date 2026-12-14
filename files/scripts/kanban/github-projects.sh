#!/usr/bin/env bash
# Backend GitHub Projects (v2) do kanban-mover.sh: chame pelo kanban-mover.sh.
# Precisa de GH_TOKEN (ou gh logado) com o escopo "project" para mover; REPO=OWNER/REPO.
set -euo pipefail
# shellcheck source=scripts/comboio.sh
source "$(dirname "$0")/../comboio.sh"
OWNER="${PROJECT_OWNER:-$(comboio_cfg github_owner)}"
PROJECT="${PROJECT_NUMBER:-$(comboio_cfg github_project)}"
REPO="${REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
case "${1:-}" in
  --titulo) gh issue view "$2" --repo "$REPO" --json title,url -q '"\(.title)\n\(.url)"'; exit 0 ;;
  --link) exit 0 ;;  # o GitHub já liga PR e issue pela branch
  --comentar) gh issue comment "$2" --repo "$REPO" --body "$3" >/dev/null; exit 0 ;;
  --fechar)
    if [ "$(gh issue view "$2" --repo "$REPO" --json state -q .state)" = OPEN ]; then
      gh issue close "$2" --repo "$REPO"
    fi
    exit 0 ;;
esac
dry=0 status=0
if [ "${1:-}" = --dry-run ]; then dry=1; shift; fi
if [ "${1:-}" = --status ]; then status=1; shift; set -- "${1:-}" -; fi
[ $# -ge 2 ] || { echo "Uso: $0 [--dry-run] <issue> <coluna> [\"Colunas|permitidas\"]" >&2; exit 2; }
n="$1" target="$2" allowed="${3:-}"
[[ "$n" =~ ^[0-9]+$ ]] || { echo "Número de issue inválido: $n" >&2; exit 2; }
# "gh project" esconde falhas da API atrás de "unknown owner type"; por isso a consulta direta.
# shellcheck disable=SC2016
data=$(gh api graphql \
  -f query='query($owner: String!, $name: String!, $login: String!, $project: Int!, $n: Int!) {
    user(login: $login) {
      projectV2(number: $project) {
        id
        field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } }
      }
    }
    repository(owner: $owner, name: $name) {
      issue(number: $n) {
        projectItems(first: 20) {
          nodes {
            id
            project { id }
            fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          }
        }
      }
    }
  }' \
  -f owner="${REPO%/*}" -f name="${REPO#*/}" -f login="$OWNER" \
  -F project="$PROJECT" -F n="$n")
project_id=$(jq -r '.data.user.projectV2.id // empty' <<<"$data")
[ -n "$project_id" ] || { echo "::error::Quadro $PROJECT de $OWNER não encontrado (o token tem o escopo project?)."; exit 1; }
item=$(jq -c --arg p "$project_id" \
  'first(.data.repository.issue.projectItems.nodes[] | select(.project.id == $p)) // empty' <<<"$data")
if [ -z "$item" ]; then
  if [ "$status" = 1 ]; then echo "fora do quadro"; else echo "::warning::Issue #$n fora do quadro."; fi
  exit 0
fi
current=$(jq -r '.fieldValueByName.name // ""' <<<"$item")
if [ "$status" = 1 ]; then echo "${current:-sem status}"; exit 0; fi
if [ -n "$allowed" ] && [ -n "$current" ] && [[ "|$allowed|" != *"|$current|"* ]]; then
  echo "Issue #$n está em $current: não movo para $target."
  exit 0
fi
field_id=$(jq -r '.data.user.projectV2.field.id' <<<"$data")
option_id=$(jq -r --arg t "$target" \
  '.data.user.projectV2.field.options[] | select(.name == $t) | .id' <<<"$data")
[ -n "$option_id" ] || { echo "Coluna inexistente: $target" >&2; exit 2; }
if [ "$dry" = 1 ]; then echo "DRY-RUN: issue #$n iria de ${current:-sem status} para $target."; exit 0; fi
# shellcheck disable=SC2016
gh api graphql \
  -f query='mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) {
    updateProjectV2ItemFieldValue(input: {projectId: $project, itemId: $item, fieldId: $field,
      value: {singleSelectOptionId: $option}}) { projectV2Item { id } }
  }' \
  -f project="$project_id" -f item="$(jq -r .id <<<"$item")" \
  -f field="$field_id" -f option="$option_id" >/dev/null
echo "Issue #$n: ${current:-sem status} → $target."
