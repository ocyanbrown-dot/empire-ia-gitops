# Lot 8d (16/12) : la charge reste à 18 après le lot 8c, alors que Prefect ne redémarre plus (0 relance) et que les
# services qui se terminent ne prennent que 0,9 cœur. La charge compte les processus qui attendent le processeur ou le
# disque ; le lot 8c a vu jusqu'à 9 commandes « gh » et plusieurs « node » qui attendaient en même temps.
#  A. Qui fait la charge : 30 relevés sur 60 s des processus qui attendent (état R ou D), comptés par unité systemd,
#     par commande, et pour « gh » par programme parent. C'est la mesure directe de la charge, pas une estimation.
#  B. Hermes : cli-gh retiré (OK d'Ocyan 16/12 17:13 aux 4 remplacements de l'audit) ; les serveurs MCP lancés par npx
#     chargés seulement quand un de leurs outils est demandé ; passerelle de Hermes redémarrée pour lire sa config
#     (clé Ghost, MEMORY.md à 4 000). Les sessions en cours de Hermes sont coupées une fois.
#  C. LiteLLM : le lot 8c l'a gardé à tort (il comptait les copies de litellm rangées dans vole/_venvs et dans un dépôt
#     cloné, qui ne lisent pas litellm-glm). Banc flash VERT au lot 8c : copie datée puis suppression (oui 16:25).
#  D. Mesure A refaite 3 min après B.
# La preuve de 25 min du lot 8c tourne encore : etat/lot8c_preuve.txt.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|master_key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"')]+/\1***/Ig'; }
S="$E/resume_lot8d.txt"; T0=$(date -u +%FT%TZ)
echo "lot 8d lancé $T0 ; charge $(cut -d' ' -f1-3 /proc/loadavg)" > "$S"
CAPA=~/empire-ia/etat/capa.jsonl; [ -f ~/empire-ia/logs/capa.jsonl ] && CAPA=~/empire-ia/logs/capa.jsonl
capa() { ( flock 9; printf '{"t":"%s","lot":"8d","geste":"%s","cible":"%s","raison":"%s","charge1":"%s"}\n' \
  "$(date -u +%FT%TZ)" "$1" "$2" "${3:-voir resume_lot8d.txt}" "$(cut -d' ' -f1 /proc/loadavg)" >> "$CAPA" ) 9>>"$CAPA.lock"; }
# Lignes du journal de Hermes écrites après un instant donné (seules les lignes datées comptent).
apres() { awk -v t="$1" '/^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] / && ($1" "$2)>=t' ~/.hermes/logs/errors.log 2>/dev/null; }

# ---------- A ----------
qui() { local O="$E/lot8d_qui_$1.txt" i
  : > /tmp/lot8d_ps_$$
  for i in $(seq 1 30); do
    ps -eo stat=,pid=,ppid=,comm=,cgroup= 2>/dev/null | awk '$1 ~ /^[RD]/' >> /tmp/lot8d_ps_$$
    sleep 2
  done
  python3 - /tmp/lot8d_ps_$$ "$1" > "$O" <<'PY'
import sys, re, collections, subprocess
u = collections.Counter(); c = collections.Counter(); d = collections.Counter(); par = collections.Counter(); gh = []
for l in open(sys.argv[1]):
    p = l.split(None, 4)
    if len(p) < 4: continue
    st, pid, ppid, comm = p[:4]; cg = p[4].strip() if len(p) > 4 else ""
    m = re.findall(r"([^/:]+\.(?:service|scope|slice))", cg)
    unit = m[-1] if m else (cg or "noyau")
    unit = re.sub(r"-[0-9a-f]{16,}.*\.scope$", "-….scope", unit)
    u[unit] += 1; c[comm] += 1
    if st.startswith("D"): d[comm] += 1
    if comm == "gh": gh.append(ppid)
for pp in set(gh):
    try: a = subprocess.run(["ps", "-o", "args=", "-p", pp], capture_output=True, text=True).stdout.strip()[:110]
    except Exception: a = ""
    par[a or ("parent " + pp + " déjà fini")] += gh.count(pp)
n = 30.0
print("== %s : processus qui attendent (R processeur, D disque), moyenne sur 30 relevés = part de la charge" % sys.argv[2])
print("total moyen : %.1f" % (sum(u.values()) / n))
print("-- par unité systemd"); [print("%5.1f  %s" % (v / n, k)) for k, v in u.most_common(15)]
print("-- par commande");      [print("%5.1f  %s%s" % (v / n, k, "  (dont %.1f en attente du disque)" % (d[k] / n) if d[k] else "")) for k, v in c.most_common(15)]
if par: print("-- qui lance gh");  [print("%5.1f  %s" % (v / n, k)) for k, v in par.most_common(8)]
PY
  rm -f /tmp/lot8d_ps_$$
  echo "A. $1 (charge $(cut -d' ' -f1-3 /proc/loadavg)) :" >> "$S"; sed -n '2,40p' "$O" | sed 's/^/   /' | head -32 >> "$S"; }
qui avant

# ---------- B : Hermes ----------
hermes() { local O="$E/lot8d_hermes.txt" H=~/.local/bin/hermes T1 R U; : > "$O"
  ( cd "$G" && nice -n 5 ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps --tags hermes 2>&1 ) > "$E/lot8d_ansible.log"
  grep -E '^vps +:' "$E/lot8d_ansible.log" | sed 's/^/Ansible /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot8d_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"
  echo "serveurs MCP : $(python3 -c 'import yaml,os; m=yaml.safe_load(open(os.path.expanduser("~/.hermes/config.yaml"))).get("mcp_servers",{}); print(", ".join(k+(" (à la demande)" if v.get("lazy") else "")+("" if v.get("enabled",True) else " (éteint)") for k,v in m.items()))' 2>&1 | cut -c1-300)" >> "$O"
  grep -q 'cli-gh' ~/.hermes/config.yaml || capa "retire de Hermes (OK Ocyan 16/12 17:13)" "mcp cli-gh"
  pkill -u "$(id -u)" -f 'any-cli-mcp-server gh' 2>/dev/null && echo "anciens cli-gh arrêtés" >> "$O"
  U=$(systemctl --user list-units --type=service --all --no-legend 2>/dev/null | awk '{print $1}' | grep -iE '^hermes.*(gateway|passerelle|serve|api)' | head -3 | tr '\n' ' ')
  echo "passerelle de Hermes : ${U:-aucune unité trouvée}" >> "$O"
  for x in $U; do systemctl --user is-active -q "$x" && systemctl --user restart "$x" && { echo "redémarrée : $x" >> "$O"; capa "redemarrage pour lire la config" "$x"; }; done
  sleep 20; T1=$(date +'%F %T')
  R=$(cd ~ && timeout 300 $H -z "Réponds seulement OK" 2>&1 | tail -2 | tr '\n' ' ' | masque | cut -c1-160)
  echo "Hermes répond (-z) : ${R:-rien}" >> "$O"
  echo "depuis ce test : 404 $(apres "$T1" | grep -c 'Model not found') ; Ghost sans clé $(apres "$T1" | grep -c 'no resolvable api_key') ; MEMORY.md trop long $(apres "$T1" | grep -c 'exceeds its char limit') ; session.create $(apres "$T1" | grep -c 'session.create')" >> "$O"
  echo "dernier 404 du journal : $(grep -E '^20.*Model not found' ~/.hermes/logs/errors.log | tail -1 | cut -c1-19)" >> "$O"
  echo "B. Hermes :" >> "$S"; sed 's/^/   /' "$O" | cut -c1-300 >> "$S"; }
hermes

# ---------- C : LiteLLM ----------
litellm() { local O="$E/lot8d_litellm.txt" VIF TGZ BANC; : > "$O"
  BANC=$(cd ~/empire-ia && REPLI_REFUS_MODELE=glm-5-3-flash-uncensored timeout 200 python3 ~/empire-ia/vole/repli_refus.py 2>&1 | grep -E '^(VERT|ROUGE)' | tail -1 | cut -c1-120)
  echo "banc flash : ${BANC:-aucune ligne}" >> "$O"
  # Dépendance vivante = un programme du système qui lit litellm-glm ou importe litellm. Les copies de litellm rangées
  # dans vole/_venvs et dans les dépôts clonés de vole/ sont des paquets, pas des appelants : elles ne comptent pas.
  VIF=$( { nice -n 19 grep -rInE 'litellm-glm|^\s*(import|from)\s+litellm' ~/.local/bin ~/.config/systemd/user ~/.hermes/config.yaml ~/.hermes/cron/jobs.json \
            ~/empire-ia/scripts --exclude-dir=tests --exclude-dir=__pycache__ --exclude='*.avant*' --exclude='*.bak*' --exclude='*.new' \
            --exclude='litellm-glm.service' 2>/dev/null
           find ~/empire-ia/vole -maxdepth 1 -name '*.py' -exec grep -HnE 'litellm-glm|^\s*(import|from)\s+litellm' {} + 2>/dev/null
           crontab -l 2>/dev/null | grep -nE 'litellm' | sed 's/^/crontab:/'; } \
        | grep -E 'empire-ia/litellm-glm|ExecStart|systemctl .*litellm|^\S+:[0-9]+:\s*(import|from)\s+litellm|crontab:' | grep -v ':\s*#' | head -20)
  echo "dépendances vivantes : ${VIF:-aucune}" | tr '\n' ' ' | masque | cut -c1-700 >> "$O"; echo >> "$O"
  if [ ! -d ~/empire-ia/litellm-glm ]; then echo "LiteLLM déjà absent" >> "$O"
  elif [ -n "$VIF" ] || ! echo "$BANC" | grep -q '^VERT'; then echo "LITELLM GARDÉ (rien supprimé)" >> "$O"
  elif ! systemctl --user is-active -q agentgateway; then echo "LITELLM GARDÉ : agentgateway inactif" >> "$O"
  else
    TGZ=~/sauvegardes/litellm-glm-$(date +%Y%m%d-%H%M).tar.gz
    tar -czf "$TGZ" -C ~ empire-ia/litellm-glm empire-ia/vole/_venvs/litellm $( [ -f ~/.config/systemd/user/litellm-glm.service ] && echo .config/systemd/user/litellm-glm.service ) 2>>"$O"
    if tar -tzf "$TGZ" 2>/dev/null | grep -q 'litellm-glm/config.yaml'; then
      echo "copie datée : $TGZ ($(du -h "$TGZ" | cut -f1)) : dossier, venv et unité" >> "$O"
      systemctl --user disable --now litellm-glm.service 2>/dev/null
      rm -f -- /home/godadmin/.config/systemd/user/litellm-glm.service
      rm -rf -- /home/godadmin/empire-ia/litellm-glm
      rm -rf -- /home/godadmin/empire-ia/vole/_venvs/litellm
      systemctl --user daemon-reload; capa "suppression service, venv et config (copie $TGZ)" "litellm-glm" "oui d Ocyan 16/12 16:25, banc flash VERT, aucune dependance vivante"
      echo "LITELLM SUPPRIMÉ $(date +%T) (retour : tar -xzf $TGZ -C ~ puis systemctl --user daemon-reload)" >> "$O"
    else echo "LITELLM GARDÉ : copie illisible" >> "$O"; fi
  fi
  echo "C. LiteLLM :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; }
litellm

# ---------- D ----------
sleep 180
qui apres
cp "$G/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md
echo "lot 8d fini $(date -u +%FT%TZ) ; charge $(cut -d' ' -f1-3 /proc/loadavg) ; mémoire libre $(free -m | awk '/^Mem/{print $7}') Mo" >> "$S"
printf "\n## %s lot 8d (GitOps)\n- qui fait la charge : etat/lot8d_qui_avant.txt et _apres.txt ; cli-gh retiré ; MCP npx à la demande ; LiteLLM : %s\n- charge : %s\n" \
  "$(date -u +%FT%TZ)" "$(tail -1 "$E/lot8d_litellm.txt" | cut -c1-80)" "$(cut -d' ' -f1-3 /proc/loadavg)" >> ~/empire-ia/JOURNAL.md
cat "$S"
