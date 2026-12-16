# Lot 9b4 (16/12) : sudo une fois. Ocyan 21:59 UTC « je dis oui! … On continue! », 22:04 UTC « OK pour tout ».
# Causes trouvées dans etat/resume_lot9b3.txt (fini 21:56 UTC), chacune réglée à la source, rien supprimé :
#  1. models.dev : le routeur visait claude-sonnet-4-5 écrit en dur, que models.dev ne liste plus (haiku et opus passaient
#     par chance). Il lit maintenant le modèle le plus récent de chaque famille, exactement ce que lancent les alias
#     « haiku », « sonnet » et « opus » de Claude Code. Si ses 3 prix sont là, LiteLLM part (accord 16:25 et 19:21 UTC).
#  2. Essai à blanc : l'assertion « Prefect à la bonne version après installation » tournait aussi à blanc, où rien n'est
#     installé ; elle était fausse puis ignorée. À blanc, on vérifie maintenant que l'installation est prévue. Plus rien d'ignoré.
#  3. aide : 1 h 20 à 1 h 50 de processeur par passage parce que chaque fichier reçoit 10 empreintes. Une seule forte
#     (sha512) voit toute modification ; tous les autres contrôles restent. Essayé d'abord sur une copie de la config.
#  4. Alerte Falco de la tour, rouge 2 min après la remise au vert : de vraies alertes arrivent. Le lot les compte par
#     règle et par programme (3 dernières heures) pour corriger la cause, pas pour les taire.
#  5. GLM passe par thesapientdirective.com/ghost (Ocyan 22:02 UTC), pas par Z.ai, donc onWatch ne peut pas lire ce
#     quota. Le lot cherche la source officielle du quota en direct : en-têtes de réponse et adresses de compte du fournisseur.
#  6. Ocyan a levé la limite de processeur chez Hostinger (22:04 UTC) : le lot mesure si c'est déjà effectif.
#  7. Réconciliation root (Ocyan 22:11 UTC « je met où mon mot de passe? ») : le mot de passe se tape une dernière fois ici,
#     dans cette fenêtre ; ensuite une minuterie de root applique seule les plays root qui ont passé les barrières.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main 2>/dev/null
if ! git -C "$G" rev-parse -q --verify origin/valide >/dev/null; then
  echo "ARRÊT : la branche valide n'existe pas encore (barrières GitHub pas encore vertes). Rien n'a été touché."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide
if ! git -C "$G" grep -q 'anthropic/@sonnet' HEAD -- amorcage/fin_litellm_9b.py; then
  echo "ARRÊT : la branche valide n'a pas encore le lot 9b4 (GitHub vérifie encore). Relance dans 5 minutes. Rien touché."; exit 1; fi
S="$E/resume_lot9b4.txt"; L="$E/lot9b4_complet.log"; : > "$L"
r() { echo "$*" >> "$S"; }
echo "lot 9b4 lancé $(date -u +%FT%TZ) (dépôt $(git -C "$G" rev-parse --short HEAD))" > "$S"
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


# --- 6. Limite de processeur levée chez Hostinger ? Mesure sous pleine charge (20 s, 2 programmes « yes ») ---
capacite() {
  r "capacité du VPS ($1) : $(nproc) cœurs vus ; $(lscpu 2>/dev/null | grep -E '^(Model name|Hypervisor vendor)' | sed 's/  */ /g' | tr '\n' ';')"
  for i in $(seq "$(nproc)"); do timeout 20 yes > /dev/null & done
  r "   sous pleine charge 20 s : $(vmstat 2 10 | tail -8 | awk '{u+=$13; s+=$14; i+=$15; st+=$17} END {printf "utilisé %.0f %%, libre %.0f %%, VOLÉ par l hébergeur %.0f %%", u/NR+s/NR, i/NR, st/NR}')"
  wait
  r "   lecture : avec la limite (9b3) le vol montait à 46 % au repos ; sans limite, le vol reste près de 0 même à pleine charge"; }

charge avant
capacite avant

# --- Mot de passe sudo : une seule fois, en mémoire vive (/dev/shm, 600), effacé à la sortie ---
trap 'rm -f /dev/shm/empire-lot9b4-sudo /dev/shm/empire-lot9b4-sudo-tour' EXIT
umask 077
read -rs -p "Mot de passe sudo de godadmin (demandé une seule fois) : " MDP; echo
printf '%s\n' "$MDP" > /dev/shm/empire-lot9b4-sudo
if ! sudo -S -p '' -v < /dev/shm/empire-lot9b4-sudo 2>/dev/null; then
  r "ARRÊT : mot de passe sudo refusé sur le VPS, rien de root n'a tourné"; unset MDP; cat "$S"; exit 1; fi
cp /dev/shm/empire-lot9b4-sudo /dev/shm/empire-lot9b4-sudo-tour
if ! ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b4-sudo 2>/dev/null; then
  read -rs -p "Sur la tour le mot de passe sudo est différent. Mot de passe sudo de la tour : " MDP; echo
  printf '%s\n' "$MDP" > /dev/shm/empire-lot9b4-sudo-tour
fi
unset MDP; umask 022
SU() { sudo -S -p '' "$@" < /dev/shm/empire-lot9b4-sudo 2>/dev/null; }
r "sudo : accepté sur le VPS$(ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b4-sudo-tour 2>/dev/null && echo ' et sur la tour' || echo ', REFUSÉ sur la tour (parts root de la tour sautées)')"

# --- Jeton Gatus (lu sur place, jamais affiché) ---
for f in ~/.config/empire/* ~/empire-ia/services/gatus/.env ~/empire-ia/services/gatus/*.env; do
  [ -f "$f" ] || continue
  v=$(grep -hE '^(export )?GATUS_TOKEN=' "$f" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' ")
  [ -n "$v" ] && { export EMPIRE_GATUS_TOKEN="$v"; r "jeton Gatus : trouvé dans $f"; break; }
done
[ -n "${EMPIRE_GATUS_TOKEN:-}" ] || r "jeton Gatus : INTROUVABLE"


# --- 3. aide : une seule empreinte forte, essayée d'abord sur une copie de sa config ---
r "aide, empreintes par fichier :"
r "   groupes définis : $(SU grep -hE '^[A-Za-z][A-Za-z0-9_]* *=' /etc/aide/aide.conf /etc/aide/aide.conf.d/* 2>/dev/null | head -12 | tr '\n' ';' | cut -c1-600)"
AIDE_EMP=""
for cand in "H = sha512" "Checksums = sha512" "Full = p+i+l+n+u+g+s+m+c+acl+xattrs+selinux+sha512"; do
  SU rm -rf /dev/shm/empire-aidetest; SU cp -a /etc/aide /dev/shm/empire-aidetest
  SU sed -i 's#/etc/aide#/dev/shm/empire-aidetest#g' /dev/shm/empire-aidetest/aide.conf
  printf '%s\n' "$cand" > /dev/shm/empire-aide-cand   # SU lit le mot de passe sur l'entrée : le contenu passe par un fichier
  SU install -m 0644 /dev/shm/empire-aide-cand /dev/shm/empire-aidetest/aide.conf.d/00_empire_ia_empreintes
  SU aide --config /dev/shm/empire-aidetest/aide.conf --config-check > /dev/null 2>&1; rc=$?
  pc=$(SU aide --config /dev/shm/empire-aidetest/aide.conf --path-check=f:/etc/passwd 2>&1 | head -2 | tr '\n' ' ')
  if [ $rc -eq 0 ] && echo "$pc" | grep -q sha512 && ! echo "$pc" | grep -qE 'md5|sha1|rmd160|tiger|haval|gost|crc32|sha256'; then
    AIDE_EMP="$cand"; r "   « $cand » : config valide, /etc/passwd vérifié par sha512 seul (et droits, propriétaire, taille, dates, inode, ACL)"; break
  fi
  r "   « $cand » : refusé (code $rc) : $(echo "$pc" | cut -c1-200)"
done
SU rm -rf /dev/shm/empire-aidetest; rm -f /dev/shm/empire-aide-cand
[ -n "$AIDE_EMP" ] || r "   aucune redéfinition prouvée : aide reste à 10 empreintes, rien changé (les groupes ci-dessus diront quoi corriger)"
AIDE_X=$(python3 -c 'import json,sys; print(json.dumps({"aide_empreintes_conf": sys.argv[1]}))' "$AIDE_EMP")

# --- Barrière 3 : essai à blanc sur les vraies machines, juste avant d'appliquer ---
r "barrière 3, essai à blanc sur le VPS et la tour (rien n'est changé) :"
A --limit vps,tour --tags modelsdev,gatus,prefect --skip-tags root -e lot9b_actif=true --check --diff > "$E/lot9b4_essai.log"
A --limit vps --tags aide --become-password-file /dev/shm/empire-lot9b4-sudo -e "$AIDE_X" --check --diff >> "$E/lot9b4_essai.log"
A --limit vps --tags gitops_racine --become-password-file /dev/shm/empire-lot9b4-sudo --check --diff >> "$E/lot9b4_essai.log"
A --limit tour --tags gitops_racine --become-password-file /dev/shm/empire-lot9b4-sudo-tour --check --diff >> "$E/lot9b4_essai.log"
recap "$E/lot9b4_essai.log"
if grep -qE '^(vps|tour) +: .*(failed|unreachable|ignored)=[1-9]' "$E/lot9b4_essai.log"; then
  r "ARRÊT : l'essai à blanc n'est pas vert (échec, injoignable ou erreur ignorée), rien n'a été appliqué (etat/lot9b4_essai.log)"; charge après; cat "$S"; exit 1; fi
r "   essai à blanc vert, aucune erreur ignorée : on applique"

r "partie sans sudo :"
A --limit vps,tour --tags modelsdev,gatus,prefect --skip-tags root -e lot9b_actif=true > "$E/lot9b4_utilisateur.log"
cat "$E/lot9b4_utilisateur.log" >> "$L"; recap "$E/lot9b4_utilisateur.log"
r "partie root VPS (aide) :"
A --limit vps --tags aide --become-password-file /dev/shm/empire-lot9b4-sudo -e "$AIDE_X" > "$E/lot9b4_root_vps.log"
cat "$E/lot9b4_root_vps.log" >> "$L"; recap "$E/lot9b4_root_vps.log"
r "   aide : $(SU aide --config /etc/aide/aide.conf --path-check=f:/etc/passwd 2>&1 | head -1 | grep -oE '(md5|sha1|rmd160|tiger|crc32b?|haval|gost|sha256|sha512)' | tr '\n' '+' ) sur /etc/passwd ; config $(SU aide --config /etc/aide/aide.conf --config-check >/dev/null 2>&1 && echo valide || echo INVALIDE)"

# --- 7. Réconciliation root : sudo une dernière fois pour l'installer, ensuite plus jamais de mot de passe ---
# Minuterie systemd de root (VPS et tour, toutes les 30 min, décalée de 15 min sur celle de godadmin) : branche valide
# seulement, commit présent dans main et jamais en recul, verrou, essai à blanc propre sinon rien, alerte Gatus puis ntfy.
r "réconciliation root (installation, puis premier passage sur chaque machine) :"
A --limit vps --tags gitops_racine --become-password-file /dev/shm/empire-lot9b4-sudo > "$E/lot9b4_racine_vps.log"
cat "$E/lot9b4_racine_vps.log" >> "$L"; recap "$E/lot9b4_racine_vps.log"
A --limit tour --tags gitops_racine --become-password-file /dev/shm/empire-lot9b4-sudo-tour > "$E/lot9b4_racine_tour.log"
cat "$E/lot9b4_racine_tour.log" >> "$L"; recap "$E/lot9b4_racine_tour.log"
ssh -o BatchMode=yes tour "sudo -S -p '' systemctl start empire-gitops-racine.service" < /dev/shm/empire-lot9b4-sudo-tour > /dev/null 2>&1 &
PT=$!
SU systemctl start empire-gitops-racine.service
wait "$PT"
r "   VPS : $(SU cat /var/log/empire-gitops-racine/dernier.txt 2>/dev/null | tr '\n' '|' | cut -c1-900)"
r "   tour : $(ssh -o BatchMode=yes tour "sudo -S -p '' cat /var/log/empire-gitops-racine/dernier.txt" < /dev/shm/empire-lot9b4-sudo-tour 2>/dev/null | tr '\n' '|' | cut -c1-900)"
r "   minuteries : VPS $(systemctl is-enabled empire-gitops-racine.timer 2>&1)/$(systemctl is-active empire-gitops-racine.timer 2>&1), tour $(ssh -o BatchMode=yes tour 'echo $(systemctl is-enabled empire-gitops-racine.timer 2>&1)/$(systemctl is-active empire-gitops-racine.timer 2>&1)' 2>/dev/null)"

# --- 1. models.dev : les 3 prix du routeur, puis fin de LiteLLM ---
r "models.dev et fin de LiteLLM :"
r "   familles chez models.dev : $(python3 -c '
import json, os
a = (json.load(open(os.path.expanduser("~/empire-ia/etat/models_dev.json"))).get("anthropic") or {}).get("models") or {}
for f in ("haiku", "sonnet", "opus"):
    l = sorted(((m.get("release_date") or "?"), k) for k, m in a.items() if f in k.split("-"))
    print(f + " " + str(len(l)) + " (plus récent " + (l[-1][1] + " " + l[-1][0] if l else "aucun") + ")", end="; ")' 2>&1)"
python3 "$G/amorcage/fin_litellm_9b.py" "$G" 2>&1 | sed 's/^/   /' >> "$S"
r "   modèle retenu par alias : $(cat "$E/prix_modelsdev_choix.json" 2>/dev/null | tr -d '\n ' )"

# --- 4. Alertes Falco de la tour : quelles règles, quels programmes (3 dernières heures) ---
r "Falco sur la tour, alertes Warning ou plus, 3 dernières heures (règle | programme | nombre) :"
ssh -o BatchMode=yes tour "sudo -S -p '' journalctl -u 'falco*' --since '-3h' -o cat --no-pager" < /dev/shm/empire-lot9b4-sudo-tour 2>/dev/null | python3 -c '
import re, sys, collections
c = collections.Counter()
for l in sys.stdin:
    m = re.search(r"\b(Emergency|Alert|Critical|Error|Warning)\b (.*)", l)
    if not m: continue
    msg = re.sub(r"\(.*", "", m.group(2)).strip()[:90]
    p = re.search(r"(?:process|proc_name|proc\.name|command)=(\S+)", l)
    f = re.search(r"(?:file|fd\.name)=(\S+)", l)
    c[(m.group(1), msg, p.group(1) if p else "?", (f.group(1)[:60] if f else ""))] += 1
for (prio, msg, prog, fic), n in c.most_common(12): print(f"   {n:5d} | {prio} | {msg} | {prog} | {fic}")
print("   total :", sum(c.values()))' >> "$S" 2>&1

# --- 5. GLM : le fournisseur réel et la source officielle de son quota en direct ---
r "GLM (flash), appel réel d'1 jeton par la passerelle 5798 :"
code=$(curl -sS -m 150 -D /dev/shm/empire-glm-h -o /dev/shm/empire-glm-b -w '%{http_code}' -H 'Content-Type: application/json' \
  -d '{"model":"glm-5-3-flash-uncensored","messages":[{"role":"user","content":"ok"}],"max_tokens":1}' 127.0.0.1:5798/v1/chat/completions 2>&1)
r "   réponse $code ; modèle qui a répondu : $(python3 -c 'import json; d=json.load(open("/dev/shm/empire-glm-b")); print(d.get("model"), "| usage", d.get("usage"))' 2>&1 | cut -c1-200)"
r "   en-têtes reçus (noms) : $(grep -oE '^[A-Za-z0-9-]+:' /dev/shm/empire-glm-h | tr '\n' ' ' | cut -c1-500)"
r "   en-têtes de quota ou de limite : $(grep -iE '^(x-)?(rate|ratelimit|limit|remaining|quota|credit|balance|usage|tokens)' /dev/shm/empire-glm-h | tr -d '\r' | tr '\n' ';' | cut -c1-400)"
for chemin in /v1/models /v1/usage /v1/credits /v1/balance /v1/account /v1/me /v1/key /v1/auth/key /v1/dashboard/billing/credit_grants; do
  c=$(curl -sS -m 20 -o /dev/shm/empire-glm-b -w '%{http_code}' "127.0.0.1:5798$chemin" 2>&1)
  r "   $chemin : $c $(python3 -c '
import json, re
d = json.load(open("/dev/shm/empire-glm-b"))
def num(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from num(v, p + "." + k)
    elif isinstance(o, (int, float)) and re.search("balance|credit|remain|limit|usage|quota|spent|total", p, re.I): yield p + "=" + str(o)
print("clés", list(d)[:8] if isinstance(d, dict) else type(d).__name__, " ".join(list(num(d))[:8]))' 2>/dev/null | cut -c1-300)"
done
r "   porte : modèle flash -> hôte (config.json, adresses seulement) : $(SU python3 -c '
import json, re
d = json.load(open("/opt/porte/config.json"))
def tour(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if not re.search("key|secret|token|pass|auth", k, re.I): yield from tour(v, p + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from tour(v, p + "[" + str(i) + "]")
    elif isinstance(o, str) and (o.startswith("http") or "glm" in o): yield p + "=" + re.sub(r"(https?://[^/]+).*", r"\1", o)
print(" ; ".join(list(tour(d))[:14]))' 2>&1 | cut -c1-700)"
rm -f /dev/shm/empire-glm-h /dev/shm/empire-glm-b

# --- 2. Gatus, 2 minutes après ---
systemctl --user start empire-preuves.service 2>/dev/null
sleep 120
r "Gatus (2 minutes après) :"
curl -fsS --max-time 15 127.0.0.1:8090/api/v1/endpoints/statuses 2>/dev/null | python3 -c '
import json, sys
noms = ("falco", "onwatch", "prefect-worker", "preuve-", "quota", "models", "racine-")
for e in json.load(sys.stdin):
    if not any(n in e.get("name", "") for n in noms): continue
    r = e.get("results") or []
    s = "aucun résultat encore" if not r else ("VERT" if r[-1].get("success") else "ROUGE " + "; ".join((r[-1].get("errors") or [])[:1] + [c.get("condition","") for c in (r[-1].get("conditionResults") or []) if not c.get("success")][:2]))
    print("   " + e.get("group", "") + "/" + e["name"] + " : " + s)' >> "$S" 2>&1 || r "   Gatus illisible"

charge après
capacite après
charge_heure
r "lot 9b4 fini $(date -u +%FT%TZ)"
cat "$S"
