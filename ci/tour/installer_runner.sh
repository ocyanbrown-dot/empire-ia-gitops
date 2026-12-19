#!/bin/bash
# Mise en place unique du runner GitHub de la tour (18/12). Lancé une fois, à la main, sur le VPS (godadmin).
# Pourquoi : les 2000 minutes gratuites de GitHub Actions du mois sont épuisées ; un runner auto-hébergé est gratuit.
# Officiel : actions/runner (le runner de GitHub) dans une machine virtuelle Incus (lxc/incus) de la tour, ci-tour.
# Les jobs font sudo et apt dans ci-tour, jamais sur la tour. Seul sudo : la tour, une fois (Incus).
# Bilan : etat/runner_tour.txt (lu par le connecteur).
set -uo pipefail
R=ocyanbrown-dot/empire-ia-gitops
E="$HOME/empire-ia/etat/runner_tour.txt"
D=$(cd "$(dirname "$0")" && pwd)
log() { echo "$(date '+%F %T') $*" | tee -a "$E"; }
: >"$E"
T=$(cat "$HOME/.config/empire/github_token")
api() { curl -fsS -H "Authorization: Bearer $T" -H "Accept: application/vnd.github+json" "$@"; }
REL=$(curl -fsS https://api.github.com/repos/actions/runner/releases/latest) || { log "ÉCHEC : version d'actions/runner illisible"; exit 1; }
V=$(printf %s "$REL" | python3 -c 'import sys,json;print(json.load(sys.stdin)["tag_name"].lstrip("v"))')
S=$(printf %s "$REL" | python3 -c 'import sys,json,re;m=re.search(r"BEGIN SHA linux-x64 -->\s*([0-9a-f]{64})",json.load(sys.stdin)["body"]);print(m.group(1) if m else "")')
[ -n "$S" ] || { log "ÉCHEC : somme sha256 d'actions/runner $V introuvable"; exit 1; }
log "actions/runner $V (sha256 vérifiée à l'installation)"
log "Étape 1/3 : Incus sur la tour (mot de passe sudo de la tour, une fois)"
scp -q "$D/ci_tour_racine.sh" "$D/ci_tour_vm.sh" tour:/tmp/ || { log "ÉCHEC : copie des scripts vers la tour"; exit 1; }
ssh -t tour 'sudo bash /tmp/ci_tour_racine.sh' || { log "ÉCHEC : Incus sur la tour"; exit 1; }
log "Étape 2/3 : jeton d'inscription du runner (valable 1 h, jamais écrit)"
REG=$(api -X POST "https://api.github.com/repos/$R/actions/runners/registration-token" 2>/dev/null \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])' 2>/dev/null)
if [ -z "$REG" ]; then
  log "Le jeton du VPS ne peut pas inscrire de runner : jeton demandé à la main"
  read -rsp "Jeton (GitHub, dépôt empire-ia-gitops, Settings, Actions, Runners, New self-hosted runner : la valeur après --token) : " REG
  echo
fi
log "Étape 3/3 : machine virtuelle ci-tour et runner (5 à 15 min)"
printf '%s\n' "$REG" | ssh tour "bash /tmp/ci_tour_vm.sh $V $S" 2>&1 | tee -a "$E" | grep -E 'OK|ÉCHEC|error'
unset REG
api "https://api.github.com/repos/$R/actions/runners" 2>/dev/null \
  | python3 -c 'import sys,json;[print("runner",r["name"],r["status"],",".join(l["name"] for l in r["labels"])) for r in json.load(sys.stdin)["runners"]]' 2>/dev/null \
  | tee -a "$E"
# Promotion unique de valide (le jeton d'Actions ne pousse jamais un commit qui change .github/workflows), en fond.
nohup bash "$D/ci_tour_promotion.sh" >/dev/null 2>&1 &
log "Promotion de valide en attente des barrières vertes sur la tour (fond, 3 h au plus)"
