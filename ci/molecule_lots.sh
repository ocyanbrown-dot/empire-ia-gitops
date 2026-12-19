#!/usr/bin/env bash
# Lots de Molecule à rejouer (Ocyan 17/12 18:40Z, CI plus rapide). Lit molecule/default/lots.json.
#   ci/molecule_lots.sh tous              -> chaque lot sur son runner, en même temps (push sur main, workflow_dispatch)
#   ci/molecule_lots.sh fichiers < liste  -> les lots touchés par les fichiers changés d'une PR
# Sortie : la matrice JSON de GitHub Actions, [{"nom": "...", "lots": "a,b"}], [] si aucun rôle testé n'a changé.
# Garde : chaque rôle de molecule/default/converge.yml est dans un seul lot, sinon rouge (jamais d'essai oublié).
set -euo pipefail
L=molecule/default/lots.json
roles_conv=$(grep -oE '^    - role: [a-z_]+' molecule/default/converge.yml | awk '{print $3}' | sort)
roles_lots=$(jq -r '.lots[].roles[]' "$L" | sort)
if [ "$roles_conv" != "$roles_lots" ]; then
  echo "::error title=lots Molecule::converge.yml et lots.json ne listent pas les mêmes rôles (chacun dans un seul lot)" >&2
  diff <(echo "$roles_conv") <(echo "$roles_lots") >&2 || true
  exit 1
fi
# 19/12 (issue #219, Molecule 339 s en un seul passage) : les lots sont indépendants, donc « tous » = chaque lot à part,
# en même temps ; la branche valide attend toujours chacun d'eux (même sévérité, rien de moins rejoué).
tous_les_lots() { jq -c '[.lots | keys[] | {nom: ., lots: .}]' "$L"; }
if [ "${1:-}" = tous ]; then
  tous_les_lots
  exit 0
fi
changes=$(cat)
# [R-15] (Ocyan 18/12 18:55 ET) : un rôle touché sans ses pannes connues remplies = rouge (ci/pannes_connues.py).
printf '%s\n' "$changes" | python3 ci/pannes_connues.py . >&2 || exit 1
touches=()
while IFS= read -r f; do
  [ -n "$f" ] || continue
  for c in $(jq -r '.communs[]' "$L"); do
    case "$f" in "$c"*) tous_les_lots; exit 0 ;; esac
  done
  for lot in $(jq -r '.lots | keys[]' "$L"); do
    for r in $(jq -r --arg l "$lot" '.lots[$l].roles[]' "$L"); do
      case "$f" in roles/"$r"/*) touches+=("$lot") ;; esac
    done
    for c in $(jq -r --arg l "$lot" '.lots[$l].chemins[]' "$L"); do
      [ "$f" = "$c" ] && touches+=("$lot")
    done
  done
done <<< "$changes"
printf '%s\n' "${touches[@]}" | sed '/^$/d' | sort -u | jq -Rcn '[inputs | {nom: ., lots: .}]'
