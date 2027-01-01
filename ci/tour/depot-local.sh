#!/usr/bin/env bash
# depot-local.sh — fournit un checkout LOCAL du depot empire-ia-gitops pour tout git
# lourd (clone/worktree/fetch/build), afin de NE JAMAIS taper l'export NFS ~/travail.
#
# Racine du "NFS qui pegue" : ~/travail est un export NFS servi par le SSD systeme de
# la tour (100.64.0.2, ~87 % plein). Quand des jobs Nomad dispatches sur d'autres nœuds
# y font leur git en parallele, la tour s'etouffe a SERVIR le NFS. Ici on travaille sur
# le disque LOCAL de l'alloc Nomad (toujours sous Nomad, jamais hors), puis on pousse
# une branche sur GitHub. ~/travail ne garde que lecture + petits fichiers relais.
#
# Usage :  cd "$(ci/tour/depot-local.sh [branche])"   # defaut: main
set -euo pipefail

BRANCHE="${1:-main}"
DEPOT_URL="${DEPOT_URL:-https://github.com/ocyanbrown-dot/empire-ia-gitops.git}"
# Disque LOCAL de l'alloc Nomad, jamais ~/travail (NFS).
BASE="${DEPOT_LOCAL_BASE:-${NOMAD_ALLOC_DIR:-${TMPDIR:-/tmp}}}"
DEST="$BASE/empire-ia-gitops"

case "$DEST" in
  */travail/*)
    echo "REFUS: $DEST est sous ~/travail (NFS). Le git lourd ne doit jamais y aller." >&2
    exit 3 ;;
esac

if [ -d "$DEST/.git" ]; then
  git -C "$DEST" fetch -q origin "$BRANCHE"
  git -C "$DEST" checkout -q -B "$BRANCHE" "origin/$BRANCHE"
else
  git clone -q --depth="${PROFONDEUR:-1}" --branch "$BRANCHE" "$DEPOT_URL" "$DEST"
fi
echo "$DEST"
