#!/usr/bin/env bash
# Géré par Ansible (empire-ia-gitops, rôle production_flux). Ne pas modifier à la main : modifier le dépôt.
# gate_heartbeat.sh : filtre de réveil (fonction officielle « script » des tâches cron de Hermes) du cron heartbeat-ame.
# Zéro appel de modèle ici. Sortie : dernière ligne = {"wakeAgent": true|false}. Toute panne interne => réveil.
# Entrées surchargeables (essais) : GATE_FAILED GATE_ACTIFS GATE_ROUGES GATE_RETARD GATE_NOW GATE_ETAT.
# Squelette 17/12 : une unité en échec ne réveille qu'à son apparition, et « file vide » ne réveille plus qu'au moment où la file SE VIDE. Depuis que le travail des agents
# part dans le cloud de Claude (Ocyan 17/12 14:50), il n'y a plus d'unité claude-tache locale : la file était vide
# en permanence et Hermes appelait le modèle à chaque passage (toutes les 30 min) sans rien de nouveau à voir.
set -u
ETAT="${GATE_ETAT:-}"; REEL=0; [ -z "$ETAT" ] && { REEL=1; ETAT="$HOME/empire-ia/etat/gate_heartbeat.json"; }
NOW="${GATE_NOW:-$(date +%s)}"
RAISONS=()

FAILED="${GATE_FAILED:-$(systemctl --user --failed --no-legend 2>/dev/null | wc -l)}"
ACTIFS="${GATE_ACTIFS:-$(systemctl --user list-units 'claude-ta[c]he-*.service' --state=running --no-legend 2>/dev/null | wc -l)}"
if [ "${GATE_ROUGES+x}" = x ]; then ROUGES="$GATE_ROUGES"; ERR_G=""
else
  ROUGES=$(curl -s -m5 http://127.0.0.1:8090/api/v1/endpoints/statuses 2>/dev/null | python3 -c '
import json,sys
d=json.load(sys.stdin)
print(" ".join(sorted(e["key"] for e in d if e.get("results") and not e["results"][-1].get("success",True))))' 2>/dev/null) && ERR_G="" || { ROUGES=""; ERR_G="lecture Gatus impossible"; }
fi
if [ "${GATE_RETARD+x}" = x ]; then RETARD="$GATE_RETARD"; ERR_K=""
else
  RETARD=$(timeout 12 hermes kanban --board plan-jour list 2>/dev/null | NOW="$NOW" python3 -c '
import os,re,sys,datetime
now=datetime.datetime.fromtimestamp(int(os.environ["NOW"])); n=0
for l in sys.stdin:
    m=re.search(r"\btodo\b.*?(\d{2})/(\d{2}) (\d{2}):(\d{2}) \|",l)
    if m:
        j,mo,h,mi=map(int,m.groups())
        try: t=datetime.datetime(now.year,mo,j,h,mi)
        except ValueError: continue
        if t<=now: n+=1
print(n)' 2>/dev/null) && ERR_K="" || { RETARD=0; ERR_K="lecture kanban impossible"; }
fi
[[ "$FAILED" =~ ^[0-9]+$ ]] || FAILED=0
[[ "$ACTIFS" =~ ^[0-9]+$ ]] || ACTIFS=0
[[ "$RETARD" =~ ^[0-9]+$ ]] || RETARD=0

# état précédent : dernier réveil, unités en échec, file et sondes rouges au passage d'avant (absent ou illisible => 0)
LU=$(ETAT="$ETAT" python3 -c '
import json,os
try: j=json.load(open(os.environ["ETAT"])); print(int(j.get("dernier_reveil",0)), int(j.get("failed",0)), int(j.get("actifs",0)), int(j.get("retard",0)), " ".join(j.get("rouges",[])))
except Exception: print(0, 0, 0, 0, "")' 2>/dev/null) || LU="0 0 0 0 "
read -r DERNIER FAILED_AVANT ACTIFS_AVANT RETARD_AVANT RESTE <<<"$LU"
[[ "${FAILED_AVANT:-}" =~ ^[0-9]+$ ]] || FAILED_AVANT=0
[[ "${DERNIER:-}" =~ ^[0-9]+$ ]] || DERNIER=0
[[ "${ACTIFS_AVANT:-}" =~ ^[0-9]+$ ]] || ACTIFS_AVANT=0
[[ "${RETARD_AVANT:-}" =~ ^[0-9]+$ ]] || RETARD_AVANT=0
ANC=" ${RESTE:-} "

[ -n "${ERR_G:-}" ] && RAISONS+=("$ERR_G")
[ -n "${ERR_K:-}" ] && RAISONS+=("$ERR_K")
# Une unité déjà en échec au passage d'avant a déjà réveillé Hermes : elle revient au plus tard avec la règle des 3 h.
[ "$FAILED" -gt "$FAILED_AVANT" ] && RAISONS+=("$FAILED unite(s) systemd en echec (etait $FAILED_AVANT)")
[ "$ACTIFS" -eq 0 ] && [ "$ACTIFS_AVANT" -gt 0 ] && RAISONS+=("file qui vient de se vider : plus aucune tache du bras en cours")
NOUV=""; for r in $ROUGES; do case "$ANC" in *" $r "*) ;; *) NOUV="$NOUV $r";; esac; done
[ -n "$NOUV" ] && RAISONS+=("nouvelle(s) sonde(s) rouge(s) :$NOUV")
# Eau 18/12 : une carte déjà en retard au passage d'avant a déjà réveillé Hermes (12:30 et 13:00 réveillés pour la
# même carte t_ac5a8ea5, VPS 34 % et 40 % à :02). Elle revient au plus tard avec la règle des 3 h, comme une unité en échec.
[ "$RETARD" -gt "$RETARD_AVANT" ] && RAISONS+=("$RETARD carte(s) todo du plan-jour en retard (etait $RETARD_AVANT)")
[ $((NOW-DERNIER)) -ge 10800 ] && RAISONS+=("3 h ou plus depuis le dernier reveil")
[ "$(date -d @"$NOW" +%F)" != "$(date -d @"$DERNIER" +%F)" ] && RAISONS+=("premier passage du jour")

ecrire(){ # $1 = dernier_reveil
  mkdir -p "$(dirname "$ETAT")" 2>/dev/null
  python3 -c '
import json,sys
json.dump({"dernier_reveil":int(sys.argv[1]),"failed":int(sys.argv[2]),"actifs":int(sys.argv[3]),"rouges":sys.argv[4].split(),"retard":int(sys.argv[6])},open(sys.argv[5],"w"))' "$1" "$FAILED" "$ACTIFS" "$ROUGES" "$ETAT" "$RETARD" 2>/dev/null \
  || echo "gate_heartbeat : ecriture de l'etat impossible ($ETAT)" >&2
}

if [ ${#RAISONS[@]} -gt 0 ]; then
  ecrire "$NOW"
  echo "Reveil du heartbeat (filtre gate_heartbeat.sh) :"
  for r in "${RAISONS[@]}"; do echo "- $r"; done
  echo "Mesures : failed=$FAILED actifs=$ACTIFS retard=$RETARD rouges=[${ROUGES}]"
  echo '{"wakeAgent": true}'
else
  ecrire "$DERNIER"
  if [ "$REEL" = 1 ]; then
    "$HOME/.config/empire/gatus_pointer.sh" heartbeat-ame true >/dev/null 2>&1 || echo "gate_heartbeat : pointeur Gatus en echec" >&2
    mkdir -p "$HOME/empire-ia/logs"
    python3 -c '
import json,sys,datetime
print(json.dumps({"ts":datetime.datetime.now().astimezone().isoformat(timespec="seconds"),"vu":sys.argv[1],"fait":"rien (wakeAgent=false, 0 appel modele)","id_taches":[],"stagne":""},ensure_ascii=False,separators=(",",":")))' \
      "failed=$FAILED actifs=$ACTIFS retard=$RETARD rouges=$(echo $ROUGES | wc -w)" >> "$HOME/empire-ia/logs/heartbeat.jsonl"
  fi
  echo '{"wakeAgent": false}'
fi
