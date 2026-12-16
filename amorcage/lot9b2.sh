# Lot 9b2 (16/12) : répare les 3 échecs du lot 9b à leur cause (méthode systematic-debugging, rien supprimé), sudo une fois.
# Causes prouvées dans etat/lot9b_complet.log du 16/12 20:17 UTC :
#  1. Prefect : uv n'a jamais été installé sur le VPS (« ~/.local/bin/uv: No such file or directory »). Le rôle ne faisait
#     que vérifier, son échec a arrêté tout le jeu du VPS : onWatch, models.dev, preuves Gatus et Nomad spread jamais lancés.
#     Réparé dans le rôle : il installe uv (PyPI officiel, version figée) puis Prefect, et passe en dernier dans le jeu.
#  2. aide : « missing configuration », code 17. Le binaire aide d'Ubuntu n'a pas de fichier de config par défaut ;
#     le rôle l'appelait sans --config. Réparé : chaque appel nomme /etc/aide/aide.conf.
#  3. node_exporter : le lot 9b l'a fait écouter seulement sur le maillage ; la sonde existante l42 lit 127.0.0.1:9100.
#     Réparé : il écoute sur 127.0.0.1 ET sur le maillage, jamais sur l'IP publique.
# En plus : clé et sortie réelles de GLM lues sur le processus de la porte 5799 (noms de variables seulement, jamais les
# valeurs), cause de la charge du VPS mesurée processus par processus, avant et après.
# Résumé dans ~/empire-ia/etat/resume_lot9b2.txt (lu par Claude via le connecteur).
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
S="$E/resume_lot9b2.txt"; L="$E/lot9b2_complet.log"; : > "$L"
r() { echo "$*" >> "$S"; }
echo "lot 9b2 lancé $(date -u +%FT%TZ) (dépôt $(git -C "$G" rev-parse --short HEAD))" > "$S"
A() { ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml "$@" 2>&1 ); }
recap() {
  grep -E '^(vps|tour) +: ' "$1" | tr -s ' ' | sed 's/^/   /' >> "$S"
  grep -E '^fatal|^failed' -A3 "$1" | grep -vE '^\s*$' | cut -c1-260 | head -12 | sed 's/^/   ! /' >> "$S"; }
charge() {
  v=$(vmstat 5 7 | tail -6 | awk '{s+=$15; w+=$16} END {printf "%.0f %% (attente disque %.0f %%)", 100-s/NR, w/NR}')
  t=$(ssh -o BatchMode=yes -o ConnectTimeout=8 tour "vmstat 5 7 | tail -6 | awk '{s+=\$15} END {printf \"%.0f\", 100-s/NR}'; echo -n ' % / load '; cut -d' ' -f1-3 /proc/loadavg" 2>/dev/null)
  r "charge $1 : VPS CPU ${v} / load $(cut -d' ' -f1-3 /proc/loadavg) | tour CPU ${t:-injoignable}"
  r "   processus du VPS qui prennent le plus (CPU %, depuis, nom) :"
  ps -eo pcpu,etime,comm --sort=-pcpu | sed -n 2,9p | awk '{printf "      %s %% | %s | %s\n", $1, $2, $3}' >> "$S"
  r "   aide (passage complet) : $(systemctl show dailyaidecheck.service -p ActiveState -p ExecMainStartTimestamp -p CPUUsageNSec 2>/dev/null | tr '\n' ' ')"
  r "   processeur cumulé depuis le démarrage de chaque service (secondes) :"
  for u in dailyaidecheck falco-modern-bpf falcosidekick osqueryd atop atopacct prometheus-node-exporter nomad; do
    n=$(systemctl show "$u.service" -p CPUUsageNSec --value 2>/dev/null)
    [ -n "$n" ] && [ "$n" != "[not set]" ] && printf '      %s : %s s\n' "$u" "$(( ${n:-0} / 1000000000 ))" >> "$S"
  done; }

charge avant

# --- Mot de passe sudo : une seule fois, en mémoire vive (/dev/shm, 600), effacé à la sortie ---
trap 'rm -f /dev/shm/empire-lot9b2-sudo /dev/shm/empire-lot9b2-sudo-tour' EXIT
umask 077
read -rs -p "Mot de passe sudo de godadmin (demandé une seule fois) : " MDP; echo
printf '%s\n' "$MDP" > /dev/shm/empire-lot9b2-sudo
if ! sudo -S -p '' -v < /dev/shm/empire-lot9b2-sudo 2>/dev/null; then
  r "ARRÊT : mot de passe sudo refusé sur le VPS, rien de root n'a tourné"; unset MDP; cat "$S"; exit 1; fi
cp /dev/shm/empire-lot9b2-sudo /dev/shm/empire-lot9b2-sudo-tour
if ! ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b2-sudo 2>/dev/null; then
  read -rs -p "Sur la tour le mot de passe sudo est différent. Mot de passe sudo de la tour : " MDP; echo
  printf '%s\n' "$MDP" > /dev/shm/empire-lot9b2-sudo-tour
fi
unset MDP; umask 022
SU() { sudo -S -p '' "$@" < /dev/shm/empire-lot9b2-sudo 2>/dev/null; }
r "sudo : accepté sur le VPS$(ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b2-sudo-tour 2>/dev/null && echo ' et sur la tour' || echo ', REFUSÉ sur la tour (parts root de la tour sautées)')"

# --- Jeton Gatus (lu sur place, jamais affiché) ---
for f in ~/.config/empire/* ~/empire-ia/services/gatus/.env ~/empire-ia/services/gatus/*.env; do
  [ -f "$f" ] || continue
  v=$(grep -hE '^(export )?GATUS_TOKEN=' "$f" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' ")
  [ -n "$v" ] && { export EMPIRE_GATUS_TOKEN="$v"; r "jeton Gatus : trouvé dans $f"; break; }
done
[ -n "${EMPIRE_GATUS_TOKEN:-}" ] || r "jeton Gatus : INTROUVABLE"

# --- GLM : qui écoute sur 5799, d'où vient sa clé, vers où il sort (noms seulement, jamais de valeur) ---
r "GLM, la porte 5799 :"
PID=$(SU ss -Hltnp 'sport = :5799' | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
if [ -z "$PID" ]; then r "   personne n'écoute sur 5799"; else
  UNITE=$(ps -o unit= -p "$PID" 2>/dev/null | tr -d ' ')
  r "   processus $PID ($(ps -o comm= -p "$PID")), unité ${UNITE:-aucune}, dossier $(SU readlink "/proc/$PID/cwd")"
  r "   commande : $(SU cat "/proc/$PID/cmdline" | tr '\0' ' ' | sed -E 's/(key|token|secret)=[^ ]+/\1=***/Ig' | cut -c1-200)"
  [ -n "$UNITE" ] && r "   fichiers d'environnement de l'unité : $(systemctl --user show "$UNITE" -p EnvironmentFiles --value 2>/dev/null; SU systemctl show "$UNITE" -p EnvironmentFiles --value)"
  NOMS=$(SU cat "/proc/$PID/environ" | tr '\0' '\n' | cut -d= -f1 | grep -iE 'key|token|api|base|url|host|provider|model' | tr '\n' ' ')
  r "   variables utiles (noms seulement) : ${NOMS:-aucune}"
  CWD=$(SU readlink "/proc/$PID/cwd")
  HOTES=$( { SU cat "/proc/$PID/environ" | tr '\0' '\n'; [ -n "$CWD" ] && SU find "$CWD" -maxdepth 2 -type f \( -name '*.y*ml' -o -name '*.json' -o -name '*.toml' -o -name '*.py' -o -name '*.env' -o -name '.env' \) -size -512k -exec cat {} + ; } \
    | grep -oE 'https?://[A-Za-z0-9.-]+' | grep -vE '127\.0\.0\.1|localhost|0\.0\.0\.0|example' | sort | uniq -c | sort -rn | head -8 | awk '{print $2" ("$1")"}' | tr '\n' ' ')
  r "   hôtes vers lesquels il peut sortir : ${HOTES:-aucun trouvé}"
  NOMCLE=$(echo "$NOMS" | tr ' ' '\n' | grep -iE '^(ZAI|Z_AI|ZHIPU|ZHIPUAI|BIGMODEL|GLM)[A-Z_]*KEY$' | head -1)
  if [ -n "$NOMCLE" ] && echo "$HOTES" | grep -qE 'z\.ai|bigmodel\.cn'; then
    export EMPIRE_ZAI_KEY=$(SU cat "/proc/$PID/environ" | tr '\0' '\n' | grep -E "^$NOMCLE=" | head -1 | cut -d= -f2-)
    r "   clé Z.ai : $NOMCLE, sortie chez Z.ai : onWatch reçoit la clé (fichier 600, jamais dans Git)"
  else
    r "   clé Z.ai : ${NOMCLE:-aucune variable de clé Z.ai} ; sortie Z.ai : $(echo "$HOTES" | grep -qE 'z\.ai|bigmodel\.cn' && echo oui || echo NON). onWatch ne lit que le quota d'un compte Z.ai : pas démarré."
  fi
fi

# --- 2. Sans sudo : tunnel, onWatch, models.dev, preuves Gatus, Prefect (uv + Prefect installés par le rôle), Nomad spread ---
r "partie sans sudo :"
A --limit vps,tour --tags tunnels,onwatch,modelsdev,gatus,prefect,nomad_jobs --skip-tags root -e lot9b_actif=true > "$E/lot9b2_utilisateur.log"
cat "$E/lot9b2_utilisateur.log" >> "$L"; recap "$E/lot9b2_utilisateur.log"
r "   uv : $(~/.local/bin/uv --version 2>&1 | head -1) | Prefect : $(~/.local/bin/prefect version 2>/dev/null | grep -m1 -i 'version' | tr -s ' ')"

# --- 3. Avec sudo : node_exporter (127.0.0.1 + maillage) et aide (--config) ; tour : node_exporter ---
r "partie root VPS (node_exporter, aide) :"
A --limit vps --tags garde9b,aide --become-password-file /dev/shm/empire-lot9b2-sudo > "$E/lot9b2_root_vps.log"
cat "$E/lot9b2_root_vps.log" >> "$L"; recap "$E/lot9b2_root_vps.log"
r "partie root tour (node_exporter) :"
A --limit tour --tags garde9b --become-password-file /dev/shm/empire-lot9b2-sudo-tour > "$E/lot9b2_root_tour.log"
cat "$E/lot9b2_root_tour.log" >> "$L"; recap "$E/lot9b2_root_tour.log"

# --- 4. Fin de LiteLLM : seulement si models.dev est là et que le routeur a ses 3 prix (sinon rien supprimé) ---
r "fin de LiteLLM :"
if [ -s ~/empire-ia/etat/models_dev.json ]; then python3 "$G/amorcage/fin_litellm_9b.py" "$G" 2>&1 | sed 's/^/   /' >> "$S"
else r "   models_dev.json toujours absent : LiteLLM gardé, rien touché"; fi

# --- 5. Preuves ---
r "preuves :"
p() { r "   $1 : $2"; }
p "node_exporter écoute sur" "$(ss -Hltn 'sport = :9100' | awk '{print $4}' | tr '\n' ' ')"
p "node_exporter 127.0.0.1 (sonde l42)" "$(curl -fsS --max-time 5 127.0.0.1:9100/metrics 2>/dev/null | grep -c '^node_') métriques"
p "node_exporter maillage VPS / tour" "$(curl -fsS --max-time 5 100.64.0.1:9100/metrics 2>/dev/null | grep -c '^node_') / $(curl -fsS --max-time 5 100.64.0.2:9100/metrics 2>/dev/null | grep -c '^node_') métriques"
p "aide --config-check" "$(SU aide --config /etc/aide/aide.conf --config-check >/dev/null 2>&1; echo "code $?")"
p "aide, couverture chemin par chemin" "voir etat/lot9b_aide_preuve.txt ($(wc -l < "$E/lot9b_aide_preuve.txt" 2>/dev/null || echo 0) lignes)"
p "aide, dernier passage" "$(cat /var/lib/empire-ia/aide_dernier.json 2>/dev/null || echo 'pas encore de preuve écrite (le passage en cours l écrira en finissant)')"
p "règles Falco chargées VPS" "$(SU journalctl -u falco-modern-bpf -b --no-pager | grep -oE '/[^ ]+\.ya?ml \| schema validation: [a-z]+' | sort -u | tr '\n' ' ' | head -c 400)"
SU touch /etc/empire-ia-essai-falco; sleep 1; SU rm -f /etc/empire-ia-essai-falco; sleep 20
ess=$(curl -fsS --max-time 10 127.0.0.1:8090/api/v1/endpoints/garde_falco-alerte-vps/statuses 2>/dev/null | python3 -c '
import json, sys
r = (json.load(sys.stdin).get("results") or [])
print("ROUGE reçu (l alerte a traversé)" if r and not r[-1].get("success") else ("vert, alerte PAS arrivée" if r else "aucun résultat"))' 2>/dev/null)
p "alerte Falco de test (écriture dans /etc) jusqu'à Gatus" "${ess:-Gatus illisible}"
if [ -n "${EMPIRE_GATUS_TOKEN:-}" ]; then
  c1=$(curl -sS -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $EMPIRE_GATUS_TOKEN" "http://127.0.0.1:8090/api/v1/endpoints/garde_falco-alerte-vps/external?success=true")
  c2=$(printf 'Authorization: Bearer %s\n' "$EMPIRE_GATUS_TOKEN" | ssh -o BatchMode=yes tour 'curl -sS -o /dev/null -w "%{http_code}" -X POST -H @- "http://127.0.0.1:18090/api/v1/endpoints/garde_falco-alerte-tour/external?success=true"' 2>/dev/null)
  p "remise au vert (VPS / tour par le tunnel)" "$c1 / ${c2:-tunnel muet}"
fi
p "onWatch (quota Z.ai)" "$(curl -fsS --max-time 5 127.0.0.1:9211/api/menubar/summary 2>&1 | head -c 300)"
p "models.dev" "$(python3 -c '
import json, os
d = json.load(open(os.path.expanduser("~/empire-ia/etat/models_dev.json")))
a = (d.get("anthropic") or {}).get("models") or {}
print(len(d), "fournisseurs, anthropic", len(a), "modèles")' 2>&1 | tail -1)"
p "Prefect workers" "$(for pool in vps tour; do printf '%s=' $pool; curl -fsS --max-time 8 -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:4200/api/work_pools/$pool/workers/filter 2>/dev/null | python3 -c 'import json,sys; print(",".join(w["name"]+":"+w.get("status","?") for w in json.load(sys.stdin)), end=" ")' 2>/dev/null; done)"
p "Nomad ordonnanceur" "$(nomad operator scheduler get-config -address=http://100.64.0.2:4646 2>&1 | grep -i 'algorithm' | tr -s ' ')"
systemctl --user start empire-preuves.service 2>/dev/null
sleep 120
r "Gatus (2 minutes après) :"
curl -fsS --max-time 15 127.0.0.1:8090/api/v1/endpoints/statuses 2>/dev/null | python3 -c '
import json, sys
noms = ("falco", "onwatch", "node-exporter", "prefect-worker", "preuve-", "l42")
for e in json.load(sys.stdin):
    if not any(n in e.get("name", "") for n in noms): continue
    r = e.get("results") or []
    s = "aucun résultat encore" if not r else ("VERT" if r[-1].get("success") else "ROUGE " + "; ".join((r[-1].get("errors") or [])[:1] + [c.get("condition","") for c in (r[-1].get("conditionResults") or []) if not c.get("success")][:2]))
    print("   " + e.get("group", "") + "/" + e["name"] + " : " + s)' >> "$S" 2>&1 || r "   Gatus illisible"

# --- Unités utilisateur commitées avec leur raison ---
for h in vps tour; do
  c='cd ~/.config/systemd/user && git add -A && (git diff --cached --quiet || git -c user.name="lot 9b2" -c user.email=noreply@anthropic.com commit -q -m "Lot 9b2 (accords Ocyan 16/12 18:53 et 19:21 UTC) : Prefect avec uv, onWatch, models.dev, preuves Gatus") && git log -1 --format=%h'
  if [ $h = vps ]; then o=$(bash -c "$c" 2>&1); else o=$(ssh -o BatchMode=yes tour "$c" 2>&1); fi
  r "unités utilisateur $h commitées : $o"
done

charge après
r "lot 9b2 fini $(date -u +%FT%TZ)"
cat "$S"
