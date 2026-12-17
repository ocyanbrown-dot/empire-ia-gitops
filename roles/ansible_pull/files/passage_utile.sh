#!/bin/bash
# Eau (17/12, Ocyan 13:22 « l'eau en priorité ») : un passage rapide (un commit vert) rejoue-t-il ce play pour rien ?
# Lancé sur le contrôleur (le VPS) au début de chaque play, seulement par le passage rapide d'ansible-pull.
# Usage : passage_utile.sh <clone> <dernier commit appliqué par ce play> [rôles du play (ansible_role_names)...]
# Sortie : les fichiers changés depuis ce commit que ce play lit, un par ligne. Rien = le play peut être sauté.
# Code 0 = liste fiable ; tout autre code = on ne sait pas, le play est joué (jamais sauté sur un doute).
# Le passage complet (toutes les 30 min après le précédent) ne passe jamais par ici : il rejoue tout, dérive comprise.
set -u
D=$1; P=$2; shift 2
ROLES=" $* "
git -C "$D" cat-file -e "$P^{commit}" 2>/dev/null || exit 3
CHANGES=$(git -C "$D" diff --name-only "$P" HEAD) || exit 3
# Texte où un chemin hors rôles peut être nommé : les rôles du play, site.yml, l'inventaire et les variables.
CORPUS=(site.yml inventory group_vars host_vars)
for r in $*; do CORPUS+=("roles/$r"); done
nomme() { (cd "$D" && grep -rqF -- "$1" "${CORPUS[@]}" 2>/dev/null); }
while IFS= read -r f; do
  [ -n "$f" ] || continue
  case "$f" in
    # Lus par personne sur les machines : journal, consignes des agents, CI de GitHub, politiques Conftest.
    CHANGEMENTS.md|README.md|AGENTS.md|CLAUDE.md|renovate.json|.github/*|ci/*|molecule/*|policy/*) continue ;;
    # Lus par tous les plays.
    site.yml|ansible.cfg|requirements.yml|inventory/*|group_vars/*|host_vars/*|taches/*) echo "$f"; continue ;;
    roles/*)
      r=${f#roles/}; r=${r%%/*}
      case "$ROLES" in *" $r "*) echo "$f" ;; esac
      continue ;;
  esac
  # Autre chemin (docs/, slo/, nomad/, amorcage/...) : lu si son chemin complet ou un de ses dossiers parents est nommé
  # dans le texte du play. docs/ seul ne compte pas : chaque document est nommé par son chemin complet.
  if nomme "$f"; then echo "$f"; continue; fi
  p=$f
  while [ "${p%/*}" != "$p" ]; do
    p=${p%/*}
    [ "$p" = docs ] && break
    if nomme "$p/"; then echo "$f"; break; fi
  done
done <<< "$CHANGES"
exit 0
