# Lot 9b3 (16/12) : sudo une fois. Ocyan 21:03 UTC « OKAY a tout… fait ce que tu penses qui va me satisfaire le plus ».
# Causes prouvées dans etat/resume_lot9b3.txt (fini 21:02 UTC) :
#  1. Un module en échec arrêtait tous les suivants (Ansible retire l'hôte au premier échec). Au 9b2, onWatch (lien 404)
#     a empêché models.dev, les preuves Gatus et Prefect (donc uv) de tourner. Réparé : chaque module est isolé, la fin
#     du jeu reste rouge en nommant ceux qui ont échoué.
#  2. onWatch : la version v2.15.1 n'existe pas ; v2.15.0 est la dernière publiée (lue au proxy Go). Il ne démarre que
#     si GLM sort chez Z.ai avec une clé Z.ai ; le lot lit enfin le vrai programme de la porte (/opt/porte).
#  3. Charge du VPS (load 25 à 28) : la mesure du 9b2 lisait la moyenne de vie des processus, fausse. Ce lot mesure le
#     vrai : top sur 10 s, chaque service systemd (systemd-cgtop), le temps volé par l'hébergeur (vmstat st) et atop sur
#     la dernière heure, processus par processus. Rien n'est arrêté à l'aveugle.
#  4. aide passe maintenant après tout le reste (priorité la plus basse, plafond 20 % d'un cœur), sans rien vérifier de moins.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
# Barrières 1 et 2 : le lot ne lit que la branche « valide », que GitHub n'avance qu'après ansible-lint et Molecule verts.
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main 2>/dev/null
if ! git -C "$G" rev-parse -q --verify origin/valide >/dev/null; then
  echo "ARRÊT : la branche valide n'existe pas encore (barrières GitHub pas encore vertes). Rien n'a été touché."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide
S="$E/resume_lot9b3.txt"; L="$E/lot9b3_complet.log"; : > "$L"
r() { echo "$*" >> "$S"; }
echo "lot 9b3 lancé $(date -u +%FT%TZ) (dépôt $(git -C "$G" rev-parse --short HEAD))" > "$S"
A() { ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml "$@" 2>&1 ); }
recap() {
  grep -E '^(vps|tour) +: ' "$1" | tr -s ' ' | sed 's/^/   /' >> "$S"
  grep -E '^fatal|^failed' -A3 "$1" | grep -vE '^\s*$' | cut -c1-260 | head -12 | sed 's/^/   ! /' >> "$S"; }
charge() {
  r "charge $1 : load $(cut -d' ' -f1-3 /proc/loadavg) sur $(nproc) cœurs"
  r "   VPS sur 30 s (vmstat) : $(vmstat 5 7 | tail -6 | awk '{u+=$13; s+=$14; i+=$15; w+=$16; st+=$17; rq+=$1; b+=$2} END {printf "utilisateur %.0f %%, système %.0f %%, libre %.0f %%, attente disque %.0f %%, VOLÉ par l hébergeur %.0f %%, en file %.1f, bloqués disque %.1f", u/NR, s/NR, i/NR, w/NR, st/NR, rq/NR, b/NR}')"
  r "   tour : $(ssh -o BatchMode=yes -o ConnectTimeout=8 tour "vmstat 5 7 | tail -6 | awk '{i+=\$15; st+=\$17} END {printf \"occupé %.0f %%, volé %.0f %%\", 100-i/NR, st/NR}'; echo -n ' / load '; cut -d' ' -f1-3 /proc/loadavg" 2>/dev/null || echo injoignable)"
  r "   processus du VPS, mesure réelle sur 10 s (top) :"
  top -b -n 2 -d 10 -w 200 -o %CPU 2>/dev/null | awk '/^top -/{n++} n==2 && /^ *[0-9]+ /{print}' | head -12 \
    | awk '{printf "      %s %% | %s | %s\n", $9, $2, $12}' >> "$S"
  r "   par service systemd, sur 10 s (systemd-cgtop) :"
  systemd-cgtop -b -n 2 -d 10 --depth=4 -r 2>/dev/null | awk 'NR>1 && $3 ~ /^[0-9.]+$/ && $3 > 2' | sort -k3 -rn | awk '!vu[$1]++' | head -12 \
    | awk '{printf "      %s %% | %s\n", $3, $1}' >> "$S"
  r "   aide : $(systemctl show dailyaidecheck.service -p ActiveState -p CPUUsageNSec -p CPUQuotaPerSecUSec 2>/dev/null | tr '\n' ' ')"; }
charge_heure() { # atop : qui a pris le processeur sur la dernière heure, cumul par nom de programme
  f=/var/log/atop/atop_$(date +%Y%m%d)
  r "   atop, dernière heure, part du processeur total par programme :"
  atop -r "$f" -b "$(date -d '-60 min' +%H:%M)" -P PRC 2>/dev/null | python3 -c '
import re, sys, collections
t = collections.Counter(); total = 0
for l in sys.stdin:
    m = re.match(r"PRC \S+ \d+ \S+ \S+ (\d+) \d+ \((.*?)\) \S \d+ (\d+) (\d+)", l)
    if not m: continue
    t[m.group(2)] += int(m.group(3)) + int(m.group(4))
total = sum(t.values()) or 1
for n, v in t.most_common(12): print(f"      {100*v/total:5.1f} % | {n}")' >> "$S" 2>&1
  r "   atopsar, processeur minute par minute (dernières 20) :"
  atopsar -r "$f" -c -b "$(date -d '-20 min' +%H:%M)" 2>/dev/null | grep -E '^[0-9]{2}:[0-9]{2}:[0-9]{2} +all' | tail -20 | sed 's/^/      /' >> "$S"; }

charge avant
charge_heure

# --- Mot de passe sudo : une seule fois, en mémoire vive (/dev/shm, 600), effacé à la sortie ---
trap 'rm -f /dev/shm/empire-lot9b3-sudo /dev/shm/empire-lot9b3-sudo-tour' EXIT
umask 077
read -rs -p "Mot de passe sudo de godadmin (demandé une seule fois) : " MDP; echo
printf '%s\n' "$MDP" > /dev/shm/empire-lot9b3-sudo
if ! sudo -S -p '' -v < /dev/shm/empire-lot9b3-sudo 2>/dev/null; then
  r "ARRÊT : mot de passe sudo refusé sur le VPS, rien de root n'a tourné"; unset MDP; cat "$S"; exit 1; fi
cp /dev/shm/empire-lot9b3-sudo /dev/shm/empire-lot9b3-sudo-tour
if ! ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b3-sudo 2>/dev/null; then
  read -rs -p "Sur la tour le mot de passe sudo est différent. Mot de passe sudo de la tour : " MDP; echo
  printf '%s\n' "$MDP" > /dev/shm/empire-lot9b3-sudo-tour
fi
unset MDP; umask 022
SU() { sudo -S -p '' "$@" < /dev/shm/empire-lot9b3-sudo 2>/dev/null; }
r "sudo : accepté sur le VPS$(ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b3-sudo-tour 2>/dev/null && echo ' et sur la tour' || echo ', REFUSÉ sur la tour (parts root de la tour sautées)')"

# --- Jeton Gatus (lu sur place, jamais affiché) ---
for f in ~/.config/empire/* ~/empire-ia/services/gatus/.env ~/empire-ia/services/gatus/*.env; do
  [ -f "$f" ] || continue
  v=$(grep -hE '^(export )?GATUS_TOKEN=' "$f" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' ")
  [ -n "$v" ] && { export EMPIRE_GATUS_TOKEN="$v"; r "jeton Gatus : trouvé dans $f"; break; }
done
[ -n "${EMPIRE_GATUS_TOKEN:-}" ] || r "jeton Gatus : INTROUVABLE"

# --- GLM : la porte 5799 et le vrai fournisseur (noms et hôtes seulement, jamais une valeur de clé) ---
r "GLM, la porte 5799 :"
PID=$(SU ss -Hltnp 'sport = :5799' | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
r "   processus : ${PID:-aucun} $(ps -o args= -p "${PID:-1}" 2>/dev/null | cut -c1-120)"
r "   unité qui la lance : $(grep -l 'porte_proxy' ~/.config/systemd/user/*.service /etc/systemd/system/*.service 2>/dev/null | tr '\n' ' ')"
r "   fichiers de /opt/porte : $(SU find /opt/porte -maxdepth 2 -type f -printf '%P ' 2>/dev/null | head -c 400)"
r "   hôtes nommés dans /opt/porte (nombre de mentions) : $(SU grep -rhoE 'https?://[A-Za-z0-9.-]+' /opt/porte 2>/dev/null | grep -vE '127\.0\.0\.1|localhost' | sort | uniq -c | sort -rn | head -8 | awk '{print $2" ("$1")"}' | tr '\n' ' ')"
r "   variables lues par la porte (noms) : $(SU grep -rhoE "(os\.environ(\.get)?\(?\[?|getenv\()[\"'][A-Z0-9_]+" /opt/porte 2>/dev/null | grep -oE '[A-Z0-9_]+$' | sort -u | tr '\n' ' ')"
r "   noms de modèles dans /opt/porte : $(SU grep -rhoE '[a-z0-9.-]*(glm|flash|minimax|uncensored)[a-z0-9.-]*' /opt/porte 2>/dev/null | sort | uniq -c | sort -rn | head -8 | awk '{print $2}' | tr '\n' ' ')"
for n in $(SU cat "/proc/${PID:-1}/environ" 2>/dev/null | tr '\0' '\n' | cut -d= -f1 | grep -E '^(ZAI|Z_AI|ZHIPU|ZHIPUAI|BIGMODEL|GLM)[A-Z_]*KEY$'); do
  if SU grep -rqE 'z\.ai|bigmodel\.cn' /opt/porte; then
    export EMPIRE_ZAI_KEY=$(SU cat "/proc/$PID/environ" | tr '\0' '\n' | grep -E "^$n=" | head -1 | cut -d= -f2-); r "   clé Z.ai : $n, sortie Z.ai prouvée : onWatch la reçoit (fichier 600)"; fi
done
[ -n "${EMPIRE_ZAI_KEY:-}" ] || r "   onWatch : pas de clé Z.ai avec sortie Z.ai prouvée, il est installé mais pas démarré"

# --- Barrière 3 : essai à blanc (--check --diff) sur les vraies machines, juste avant d'appliquer ---
r "barrière 3, essai à blanc sur le VPS et la tour (rien n'est changé) :"
A --limit vps,tour --tags tunnels,onwatch,modelsdev,gatus,prefect,nomad_jobs --skip-tags root -e lot9b_actif=true --check --diff > "$E/lot9b3_essai.log"
A --limit vps --tags garde9b,aide --become-password-file /dev/shm/empire-lot9b3-sudo --check --diff >> "$E/lot9b3_essai.log"
recap "$E/lot9b3_essai.log"
if grep -qE '^(vps|tour) +: .*(failed|unreachable)=[1-9]' "$E/lot9b3_essai.log"; then
  r "ARRÊT : l'essai à blanc a échoué, rien n'a été appliqué (détail dans etat/lot9b3_essai.log)"; charge après; cat "$S"; exit 1; fi
r "   essai à blanc vert : on applique"

# --- 2. Sans sudo : tunnel, onWatch, models.dev, preuves Gatus, Prefect (uv + Prefect installés par le rôle), Nomad spread ---
r "partie sans sudo :"
A --limit vps,tour --tags tunnels,onwatch,modelsdev,gatus,prefect,nomad_jobs --skip-tags root -e lot9b_actif=true > "$E/lot9b3_utilisateur.log"
cat "$E/lot9b3_utilisateur.log" >> "$L"; recap "$E/lot9b3_utilisateur.log"
r "   uv : $(~/.local/bin/uv --version 2>&1 | head -1) | Prefect : $(~/.local/bin/prefect version 2>/dev/null | grep -m1 -i 'version' | tr -s ' ')"

# --- 3. Avec sudo : node_exporter (127.0.0.1 + maillage) et aide (--config) ; tour : node_exporter ---
r "partie root VPS (aide en priorité basse, node_exporter) :"
A --limit vps --tags garde9b,aide --become-password-file /dev/shm/empire-lot9b3-sudo > "$E/lot9b3_root_vps.log"
cat "$E/lot9b3_root_vps.log" >> "$L"; recap "$E/lot9b3_root_vps.log"
r "partie root tour (node_exporter) :"
A --limit tour --tags garde9b --become-password-file /dev/shm/empire-lot9b3-sudo-tour > "$E/lot9b3_root_tour.log"
cat "$E/lot9b3_root_tour.log" >> "$L"; recap "$E/lot9b3_root_tour.log"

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
  c='cd ~/.config/systemd/user && git add -A && (git diff --cached --quiet || git -c user.name="lot 9b3" -c user.email=noreply@anthropic.com commit -q -m "Lot 9b3 (accords Ocyan 16/12 18:53 et 19:21 UTC) : Prefect avec uv, onWatch, models.dev, preuves Gatus") && git log -1 --format=%h'
  if [ $h = vps ]; then o=$(bash -c "$c" 2>&1); else o=$(ssh -o BatchMode=yes tour "$c" 2>&1); fi
  r "unités utilisateur $h commitées : $o"
done

charge après
charge_heure
r "lot 9b3 fini $(date -u +%FT%TZ)"
cat "$S"
