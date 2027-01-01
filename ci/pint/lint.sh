#!/usr/bin/env bash
# Barrière pint : rend les règles Prometheus (depuis leurs gabarits, comme Ansible) puis les passe au linter pint.
#
#   ci/pint/lint.sh --offline    vérifications STATIQUES seules (aucune requête) — le mode du CI GitHub.
#   ci/pint/lint.sh              en plus promql/series contre Prometheus (sélecteur mort) — côté cluster, ou au CI
#                                une fois l'accès au tailnet donné.
#
# Variables :
#   PINT        chemin du binaire pint (défaut : « pint » sur le PATH).
#   PINT_BASE   (en ligne) ref git de base : ne vérifie EN LIGNE que les règles changées vs cette base (rules_diff.py),
#               pour ne pas signaler les sélecteurs, légitimement encore absents, des modules pas encore déployés.
set -euo pipefail

RACINE=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
cd "$RACINE"
PINT=${PINT:-pint}
CFG="ci/pint/.pint.hcl"
NIVEAUX_J2="roles/verite/templates/regles_niveaux.yml.j2"
VERITE_J2="roles/verite/templates/regles_verite.yml.j2"
FICHES="docs/SLO_MODULES.json"

HORS_LIGNE=0
[ "${1:-}" = "--offline" ] && HORS_LIGNE=1

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# Rend le fichier des niveaux comme le rôle verite (trim_blocks), depuis un gabarit et des fiches donnés.
rendre_niveaux() {  # $1=gabarit $2=fiches.json $3=sortie
  python3 -c 'import json,jinja2,sys
open(sys.argv[3],"w",encoding="utf-8").write(
  jinja2.Environment(trim_blocks=True).from_string(open(sys.argv[1],encoding="utf-8").read())
  .render(verite_fiches=json.load(open(sys.argv[2],encoding="utf-8"))["modules"]))' "$1" "$2" "$3"
}
rendre_verite() {  # $1=gabarit $2=sortie
  python3 -c 'import jinja2,sys
open(sys.argv[2],"w",encoding="utf-8").write(jinja2.Template(open(sys.argv[1],encoding="utf-8").read()).render())' "$1" "$2"
}

echo "== pint : rendu des règles de la tête =="
rendre_niveaux "$NIVEAUX_J2" "$FICHES" "$WORK/niveaux.tete.yml"
rendre_verite  "$VERITE_J2"                "$WORK/verite.tete.yml"

if [ "$HORS_LIGNE" = 1 ]; then
  echo "== pint --offline lint (vérifications statiques) =="
  exec "$PINT" -c "$CFG" --offline lint "$WORK/niveaux.tete.yml" "$WORK/verite.tete.yml"
fi

# ---- En ligne (promql/series) ----
if [ -n "${PINT_BASE:-}" ] && git rev-parse --verify -q "$PINT_BASE" >/dev/null; then
  echo "== pint lint EN LIGNE, règles changées vs $PINT_BASE seulement =="
  git show "$PINT_BASE:$NIVEAUX_J2" > "$WORK/niveaux.j2.base" 2>/dev/null || : > "$WORK/niveaux.j2.base"
  git show "$PINT_BASE:$VERITE_J2"  > "$WORK/verite.j2.base"  2>/dev/null || : > "$WORK/verite.j2.base"
  git show "$PINT_BASE:$FICHES"     > "$WORK/fiches.base"     2>/dev/null || : > "$WORK/fiches.base"
  if [ -s "$WORK/niveaux.j2.base" ] && [ -s "$WORK/fiches.base" ]; then
    rendre_niveaux "$WORK/niveaux.j2.base" "$WORK/fiches.base" "$WORK/niveaux.base.yml"
  else : > "$WORK/niveaux.base.yml"; fi
  if [ -s "$WORK/verite.j2.base" ]; then
    rendre_verite "$WORK/verite.j2.base" "$WORK/verite.base.yml"
  else : > "$WORK/verite.base.yml"; fi
  python3 ci/pint/rules_diff.py "$WORK/niveaux.base.yml" "$WORK/niveaux.tete.yml" > "$WORK/niveaux.changees.yml"
  python3 ci/pint/rules_diff.py "$WORK/verite.base.yml"  "$WORK/verite.tete.yml"  > "$WORK/verite.changees.yml"
  exec "$PINT" -c "$CFG" lint "$WORK/niveaux.changees.yml" "$WORK/verite.changees.yml"
fi

echo "== pint lint EN LIGNE, jeu complet des règles rendues =="
exec "$PINT" -c "$CFG" lint "$WORK/niveaux.tete.yml" "$WORK/verite.tete.yml"
