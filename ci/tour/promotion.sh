#!/bin/bash
# Promotion unique de valide (18/12), lancée en fond par installer_runner.sh. Le jeton d'Actions ne pousse jamais un
# commit qui change .github/workflows : le passage des barrières sur la tour en est un. Dès que main porte runs-on
# [self-hosted, tour] ET que lint et Molecule y sont verts, valide avance sur ce commit (avance seulement, jamais de force).
set -uo pipefail
R=ocyanbrown-dot/empire-ia-gitops
E="$HOME/empire-ia/etat/runner_tour.txt"
T=$(cat "$HOME/.config/empire/github_token")
api() { curl -fsS -H "Authorization: Bearer $T" -H "Accept: application/vnd.github+json" "$@"; }
log() { echo "$(date '+%F %T') $*" >>"$E"; }
for _ in $(seq 1 180); do
  M=$(api "https://api.github.com/repos/$R/commits/main" | python3 -c 'import sys,json;print(json.load(sys.stdin)["sha"])')
  if api -H "Accept: application/vnd.github.raw" "https://api.github.com/repos/$R/contents/.github/workflows/barrieres.yml?ref=$M" | grep -q "self-hosted, tour"; then
    ETAT=$(api "https://api.github.com/repos/$R/commits/$M/check-runs?per_page=100" | python3 -c '
import sys, json
r = [c for c in json.load(sys.stdin)["check_runs"] if c["name"].startswith(("1.", "2. Molecule"))]
if any(c["conclusion"] in ("failure", "cancelled", "timed_out") for c in r): print("rouge")
elif any(c["name"].startswith("1.") for c in r) and any(c["name"].startswith("2. Molecule") for c in r) and all(c["conclusion"] == "success" for c in r): print("vert")
else: print("attente")')
    case "$ETAT" in
      vert)
        if api -X PATCH "https://api.github.com/repos/$R/git/refs/heads/valide" -d "{\"sha\":\"$M\",\"force\":false}" >/dev/null; then
          log "PROMOTION_OK valide = $M (barrières vertes sur la tour)"
        else
          log "ÉCHEC promotion de valide sur $M (jeton du VPS refusé)"
        fi
        exit 0 ;;
      rouge) log "Barrières rouges sur la tour pour $M : promotion annulée, l'intégrateur répare"; exit 0 ;;
    esac
  fi
  sleep 60
done
log "Promotion abandonnée après 3 h sans barrières vertes sur main"
