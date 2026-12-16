# Lot 9b (16/12) : sudo une seule fois. Accords d'Ocyan : 18:53 UTC « GÉNIAL JE VEUX TOUT » (onWatch, Falco, Prefect pull,
# cache Prefect, bpftune), 19:21 UTC « OUI À TOUT » (atop, node_exporter, models.dev puis fin de LiteLLM, Gatus « a produit »),
# aide resserré « en autant qu'elle ne rate rien » (preuve chemin par chemin), osquery (15/12).
# Ce qui est fait :
#  1. charge mesurée avant (VPS et tour)
#  2. sans sudo : tunnel gatus-vers-tour, onWatch, models.dev, sondes Gatus, Prefect (VPS 1, tour 4, cache), Nomad spread
#  3. avec sudo (mot de passe demandé UNE fois, gardé en mémoire vive puis effacé) : Falco + falcosidekick, bpftune,
#     atop, node_exporter, osquery (VPS et tour), aide resserré (VPS)
#  4. fin de LiteLLM seulement si le routeur a ses 3 prix via models.dev et qu'aucune référence active ne reste
#  5. preuves : chaque module répond ET a produit ; une vraie alerte Falco de test traverse jusqu'à Gatus puis est remise au vert
#  6. charge mesurée après ; résumé dans ~/empire-ia/etat/resume_lot9b.txt (lu par Claude via le connecteur)
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
S="$E/resume_lot9b.txt"; L="$E/lot9b_complet.log"; : > "$L"
r() { echo "$*" >> "$S"; }
echo "lot 9b lancé $(date -u +%FT%TZ)" > "$S"
A() { ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml "$@" 2>&1 ); }
recap() { # $1 = journal d'un passage ansible
  grep -E '^(vps|tour) +: ' "$1" | tr -s ' ' | sed 's/^/   /' >> "$S"
  grep -E '^fatal|^failed' -A3 "$1" | grep -vE '^\s*$' | cut -c1-260 | head -12 | sed 's/^/   ! /' >> "$S"; }
charge() { # CPU occupé moyen sur 30 s (100 - idle de vmstat) et loadavg
  v=$(vmstat 5 7 | tail -6 | awk '{s+=$15} END {printf "%.0f", 100-s/NR}')
  t=$(ssh -o BatchMode=yes -o ConnectTimeout=8 tour "vmstat 5 7 | tail -6 | awk '{s+=\$15} END {printf \"%.0f\", 100-s/NR}'; echo -n ' / load '; cut -d' ' -f1-3 /proc/loadavg" 2>/dev/null)
  r "charge $1 : VPS CPU ${v} % / load $(cut -d' ' -f1-3 /proc/loadavg) | tour CPU ${t:-injoignable}"; }

charge avant

# --- Mot de passe sudo : demandé une seule fois, fichier en mémoire vive (/dev/shm, 600), effacé à la sortie ---
trap 'rm -f /dev/shm/empire-lot9b-sudo /dev/shm/empire-lot9b-sudo-tour' EXIT
umask 077
read -rs -p "Mot de passe sudo de godadmin (demandé une seule fois) : " MDP; echo
printf '%s\n' "$MDP" > /dev/shm/empire-lot9b-sudo
if ! sudo -S -p '' -v < /dev/shm/empire-lot9b-sudo 2>/dev/null; then
  r "ARRÊT : mot de passe sudo refusé sur le VPS, rien de root n'a tourné"; unset MDP; cat "$S"; exit 1; fi
cp /dev/shm/empire-lot9b-sudo /dev/shm/empire-lot9b-sudo-tour
if ! ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b-sudo 2>/dev/null; then
  read -rs -p "Sur la tour le mot de passe sudo est différent. Mot de passe sudo de la tour : " MDP; echo
  printf '%s\n' "$MDP" > /dev/shm/empire-lot9b-sudo-tour
fi
unset MDP; umask 022
r "sudo : accepté sur le VPS$(ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot9b-sudo-tour 2>/dev/null && echo ' et sur la tour' || echo ', REFUSÉ sur la tour (parts root de la tour sautées)')"

# --- Secrets lus sur place, jamais affichés : jeton Gatus et clé Z.ai ---
for f in ~/.config/empire/* ~/empire-ia/services/gatus/.env ~/empire-ia/services/gatus/*.env; do
  [ -f "$f" ] || continue
  v=$(grep -hE '^(export )?GATUS_TOKEN=' "$f" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' ")
  [ -n "$v" ] && { export EMPIRE_GATUS_TOKEN="$v"; r "jeton Gatus : trouvé dans $f"; break; }
done
[ -n "${EMPIRE_GATUS_TOKEN:-}" ] || r "jeton Gatus : INTROUVABLE (falcosidekick installé mais pas démarré, sondes externes muettes)"
for f in ~/.config/agentgateway/* ~/.hermes/.env ~/.config/empire*/* ~/empire-ia/services/*/.env; do
  [ -f "$f" ] || continue
  l=$(grep -hoE '^(export )?(ZAI_API_KEY|ZHIPUAI_API_KEY|ZHIPU_API_KEY|Z_AI_API_KEY|GLM_API_KEY)=' "$f" 2>/dev/null | head -1)
  [ -n "$l" ] || continue
  n=${l#export }; n=${n%=}
  export EMPIRE_ZAI_KEY=$(grep -hE "^(export )?$n=" "$f" | head -1 | cut -d= -f2- | tr -d "\"' ")
  r "clé Z.ai : $n trouvée dans $f"; break
done
[ -n "${EMPIRE_ZAI_KEY:-}" ] || r "clé Z.ai : aucune trouvée (onWatch installé, pas démarré)"
r "GLM sort vers : $(grep -rhoE 'https?://[A-Za-z0-9.-]+' ~/.config/agentgateway/ 2>/dev/null | grep -vE '127\.0\.0\.1|localhost' | sort -u | tr '\n' ' ')"

# --- falcosidekick : dernière version stable 2.x et ses sommes de contrôle, lues chez GitHub ---
FS=$(curl -fsS --max-time 30 https://api.github.com/repos/falcosecurity/falcosidekick/releases/latest | python3 -c '
import json, re, sys
d = json.load(sys.stdin); a = {x["name"]: x["browser_download_url"] for x in d.get("assets", [])}
t = [u for n, u in a.items() if re.search(r"linux_amd64\.tar\.gz$", n)]
c = [u for n, u in a.items() if "checksums" in n]
print(d.get("tag_name", "?"), t[0] if t else "", c[0] if c else "")' 2>/dev/null)
read -r FS_V FS_ARCH FS_SOM <<< "$FS"
r "falcosidekick : version ${FS_V:-introuvable}"

# --- Prefect du VPS à la version déclarée (même que la tour) ---
grep -q "3.9.8" <(~/.local/bin/prefect version 2>/dev/null) || ~/.local/bin/uv tool install --force "prefect==3.9.8" >> "$L" 2>&1
r "Prefect VPS : $(~/.local/bin/prefect version 2>/dev/null | grep -m1 -i 'version' | tr -s ' ')"

# --- 2. Sans sudo ---
r "partie sans sudo :"
A --limit vps,tour --tags tunnels,onwatch,modelsdev,gatus,prefect,nomad_jobs --skip-tags root -e lot9b_actif=true > "$E/lot9b_utilisateur.log"
cat "$E/lot9b_utilisateur.log" >> "$L"; recap "$E/lot9b_utilisateur.log"

# --- 3. Avec sudo, VPS puis tour ---
X=(-e "falcosidekick_url_archive=$FS_ARCH" -e "falcosidekick_url_sommes=$FS_SOM")
r "partie root VPS (Falco, bpftune, atop, node_exporter, osquery, aide) :"
A --limit vps --tags garde9b,osquery,aide --become-password-file /dev/shm/empire-lot9b-sudo "${X[@]}" > "$E/lot9b_root_vps.log"
cat "$E/lot9b_root_vps.log" >> "$L"; recap "$E/lot9b_root_vps.log"
r "partie root tour (Falco, bpftune, atop, node_exporter, osquery) :"
A --limit tour --tags garde9b,osquery --become-password-file /dev/shm/empire-lot9b-sudo-tour "${X[@]}" > "$E/lot9b_root_tour.log"
cat "$E/lot9b_root_tour.log" >> "$L"; recap "$E/lot9b_root_tour.log"

# --- 4. Fin de LiteLLM (sûre : test d'abord, archive vérifiée, sinon rien supprimé) ---
r "fin de LiteLLM :"
python3 "$G/amorcage/fin_litellm_9b.py" "$G" 2>&1 | sed 's/^/   /' >> "$S"

# --- 5. Preuves ---
r "preuves :"
p() { r "   $1 : $2"; }
p "Falco VPS santé" "$(curl -fsS --max-time 5 127.0.0.1:8767/healthz 2>&1 | head -c 80)"
p "Falco tour santé" "$(curl -fsS --max-time 5 100.64.0.2:8767/healthz 2>&1 | head -c 80)"
p "falcosidekick VPS" "$(curl -fsS --max-time 5 127.0.0.1:2801/healthz 2>&1 | head -c 80)"
p "falcosidekick tour" "$(ssh -o BatchMode=yes tour 'curl -fsS --max-time 5 127.0.0.1:2801/healthz' 2>&1 | head -c 80)"
p "règles Falco chargées VPS" "$(sudo -S -p '' journalctl -u falco-modern-bpf -b --no-pager < /dev/shm/empire-lot9b-sudo 2>/dev/null | grep -oE 'Loading rules from[^:]*: *[^ ]+|regles-empire-ia[^ ]*' | sort -u | tr '\n' ' ' | head -c 300)"
# Vraie alerte de bout en bout : écriture dans /etc par un processus hors Ansible -> Falco -> sidekick -> Gatus (rouge), puis remise au vert.
sudo -S -p '' touch /etc/empire-ia-essai-falco < /dev/shm/empire-lot9b-sudo 2>/dev/null; sleep 1
sudo -S -p '' rm -f /etc/empire-ia-essai-falco < /dev/shm/empire-lot9b-sudo 2>/dev/null; sleep 20
ess=$(curl -fsS --max-time 10 127.0.0.1:8090/api/v1/endpoints/garde_falco-alerte-vps/statuses 2>/dev/null | python3 -c '
import json,sys; d=json.load(sys.stdin); r=d.get("results") or []
print(("ROUGE reçu (" + str((r[-1].get("errors") or [""])[0]) + ")") if r and not r[-1].get("success") else "aucune alerte reçue")' 2>/dev/null)
p "alerte Falco de test (écriture dans /etc)" "${ess:-Gatus illisible}"
if [ -n "${EMPIRE_GATUS_TOKEN:-}" ]; then
  c1=$(curl -sS -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $EMPIRE_GATUS_TOKEN" "http://127.0.0.1:8090/api/v1/endpoints/garde_falco-alerte-vps/external?success=true")
  c2=$(printf 'Authorization: Bearer %s\n' "$EMPIRE_GATUS_TOKEN" | ssh -o BatchMode=yes tour 'curl -sS -o /dev/null -w "%{http_code}" -X POST -H @- "http://127.0.0.1:18090/api/v1/endpoints/garde_falco-alerte-tour/external?success=true"' 2>/dev/null)
  p "remise au vert (VPS / tour par le tunnel)" "$c1 / ${c2:-tunnel muet}"
fi
p "onWatch (quota Z.ai)" "$(curl -fsS --max-time 5 127.0.0.1:9211/api/menubar/summary 2>&1 | head -c 300)"
p "node_exporter VPS" "$(curl -fsS --max-time 5 100.64.0.1:9100/metrics 2>/dev/null | grep -c '^node_') métriques, $(curl -fsS --max-time 5 100.64.0.1:9100/metrics 2>/dev/null | grep -m1 '^node_load1 ')"
p "node_exporter tour" "$(curl -fsS --max-time 5 100.64.0.2:9100/metrics 2>/dev/null | grep -c '^node_') métriques, $(curl -fsS --max-time 5 100.64.0.2:9100/metrics 2>/dev/null | grep -m1 '^node_load1 ')"
p "atop VPS" "$(ls -la /var/log/atop/atop_$(date +%Y%m%d) 2>&1 | awk '{print $5, $6, $7, $8}')"
p "atop tour" "$(ssh -o BatchMode=yes tour 'ls -la /var/log/atop/atop_$(date +%Y%m%d)' 2>&1 | awk '{print $5, $6, $7, $8}')"
p "bpftune VPS / tour" "$(systemctl is-active bpftune 2>&1) / $(ssh -o BatchMode=yes tour 'systemctl is-active bpftune' 2>&1)"
grep -h 'bpftune_absent' "$E"/lot9b_root_*.log | head -2 | sed 's/^/      /' >> "$S"
p "osquery VPS" "$(osqueryi --json 'select count(*) as n from processes;' 2>&1 | tr -d '\n ' | head -c 80)"
p "osquery tour" "$(ssh -o BatchMode=yes tour "osqueryi --json 'select count(*) as n from processes;'" 2>&1 | tr -d '\n ' | head -c 80)"
p "models.dev" "$(python3 - <<'PY'
import json, os
try:
    d = json.load(open(os.path.expanduser("~/empire-ia/etat/models_dev.json")))
except Exception as e:
    print("illisible:", e); raise SystemExit
a = (d.get("anthropic") or {}).get("models") or {}
z = (d.get("zai") or d.get("zhipuai") or {}).get("models") or {}
print(len(d), "fournisseurs; anthropic", len(a), "modèles; zai", len(z), "modèles;",
      "sonnet-4-5:", (a.get("claude-sonnet-4-5") or {}).get("cost"), "; flash zai:", [k for k in z if "flash" in k][:6])
PY
)"
p "Prefect workers" "$(for pool in vps tour; do printf '%s=' $pool; curl -fsS --max-time 8 -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:4200/api/work_pools/$pool/workers/filter 2>/dev/null | python3 -c 'import json,sys; print(",".join(w["name"]+":"+w.get("status","?") for w in json.load(sys.stdin)), end=" ")' 2>/dev/null; done)"
p "Nomad ordonnanceur" "$(nomad operator scheduler get-config -address=http://100.64.0.2:4646 2>&1 | grep -i 'algorithm' | tr -s ' ')"
systemctl --user start empire-preuves.service 2>/dev/null
sleep 120
r "Gatus (2 minutes après) :"
curl -fsS --max-time 15 127.0.0.1:8090/api/v1/endpoints/statuses 2>/dev/null | python3 -c '
import json, sys
noms = ("falco", "onwatch", "node-exporter", "prefect-worker", "preuve-")
for e in json.load(sys.stdin):
    if not any(n in e.get("name", "") for n in noms): continue
    r = e.get("results") or []
    s = "aucun résultat encore" if not r else ("VERT" if r[-1].get("success") else "ROUGE " + "; ".join((r[-1].get("errors") or [])[:1] + [c.get("condition","") for c in (r[-1].get("conditionResults") or []) if not c.get("success")][:2]))
    print("   " + e.get("group", "") + "/" + e["name"] + " : " + s)' >> "$S" 2>&1 || r "   Gatus illisible"

# --- aide : passage complet lancé maintenant avec la règle resserrée (rapport écrit à la fin par le service lui-même) ---
sudo -S -p '' systemctl start --no-block dailyaidecheck.service < /dev/shm/empire-lot9b-sudo 2>/dev/null && r "aide : passage complet lancé (preuve : /var/lib/empire-ia/aide_dernier.json et sonde preuve-aide-rapport)"
r "aide, couverture chemin par chemin : voir etat/lot9b_aide_preuve.txt"

# --- Unités utilisateur commitées avec leur raison (la dérive les verrait sinon) ---
for h in vps tour; do
  c='cd ~/.config/systemd/user && git add -A && (git diff --cached --quiet || git -c user.name="lot 9b" -c user.email=noreply@anthropic.com commit -q -m "Lot 9b (accords Ocyan 16/12 18:53 et 19:21 UTC) : unités Prefect, onWatch, models.dev, preuves Gatus, tunnel gatus-vers-tour") && git log -1 --format=%h'
  if [ $h = vps ]; then o=$(bash -c "$c" 2>&1); else o=$(ssh -o BatchMode=yes tour "$c" 2>&1); fi
  r "unités utilisateur $h commitées : $o"
done

touch ~/empire-ia/etat/lot9b_fait   # la minuterie ansible-pull garde désormais ces réglages en place toutes les 30 min
charge après
r "lot 9b fini $(date -u +%FT%TZ)"
cat "$S"
