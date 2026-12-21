#!/usr/bin/env bash
# Lots de Molecule à rejouer (Ocyan 17/12 18:40Z, CI plus rapide). Lit molecule/default/lots.json.
#   ci/molecule_lots.sh tous              -> chaque lot sur son runner, en même temps (fin de chapitre seulement)
#   ci/molecule_lots.sh fichiers < liste  -> les lots touchés par les fichiers changés d'une PR ou d'un push
# Un fichier commun changé (« communs » : scénario, collections, workflow, ce script) joue le seul lot témoin, plus les
# lots dont une tâche de converge.yml ou verify.yml a changé depuis BASE (défaut HEAD^1). [R-28], issue #697.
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
lots_du_scenario() {
  # Lots nommés par les tâches ajoutées, changées ou retirées d'un fichier du scénario (« 'lot' in lots_essai »).
  python3 - "$1" "${BASE:-HEAD^1}" <<'PY'
import re, subprocess, sys
f, base = sys.argv[1:]
def blocs(t):
    return set(re.split(r"(?m)^(?=    - )", t))
r = subprocess.run(["git", "show", "%s:%s" % (base, f)], capture_output=True, text=True)
if r.returncode:
    sys.exit("::error title=R-28::%s illisible au commit de base %s" % (f, base))
for b in blocs(r.stdout) ^ blocs(open(f, encoding="utf-8").read()):
    print("\n".join(re.findall(r"'(\w+)' in lots_essai", b)))
PY
}
touches=()
while IFS= read -r f; do
  [ -n "$f" ] || continue
  for c in $(jq -r '.communs[]' "$L"); do
    case "$f" in "$c"*) touches+=("$(jq -r .temoin "$L")") ;; esac
  done
  case "$f" in molecule/default/converge.yml|molecule/default/verify.yml)
    l=$(lots_du_scenario "$f")
    for lot in $l; do touches+=("$lot"); done ;;
  esac
  for lot in $(jq -r '.lots | keys[]' "$L"); do
    for r in $(jq -r --arg l "$lot" '.lots[$l].roles[]' "$L"); do
      case "$f" in roles/"$r"/*) touches+=("$lot") ;; esac
    done
    for c in $(jq -r --arg l "$lot" '.lots[$l].chemins[]' "$L"); do
      [ "$f" = "$c" ] && touches+=("$lot")
    done
  done
done <<< "$changes"
printf '%s\n' ${touches[@]+"${touches[@]}"} | sed '/^$/d' | sort -u | jq -Rcn '[inputs | {nom: ., lots: .}]'
