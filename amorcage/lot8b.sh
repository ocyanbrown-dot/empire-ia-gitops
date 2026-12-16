# Lot 8b (16/12, urgent) : Hermes ne s'ouvre plus et le VPS étouffe (charge 20 sur 2 cœurs).
# Cause lue le 16/12 : ~20 minuteries qui tournent chaque minute ou toutes les 5 min, plus Hermes, sont restées sur
# le VPS ; « l'eau » (lots 6 et 7) n'a déplacé que les gros services. rea passait par npx et bloquait l'ouverture de
# Hermes 30 s ; 3 tâches cron de Hermes demandaient le modèle « sonnet », inconnu d'agentgateway (404).
#  A. Mesure du processeur PAR UNITÉ, avant (systemd-cgtop, top, et le total « Consumed » du journal sur 1 h).
#  B. Délestage (bloc d'Ocyan du 16/12 17:13) : on garde le chemin critique ; 13 minuteries non critiques arrêtées
#     jusqu'au jeudi 17/12 07:00 (retour automatique par une minuterie persistante, sauf celles que le lot 9 aura
#     déplacées vers la tour) ; les tâches métier passent dans ouvriers.slice (processeur bridé, priorité basse).
#     Chaque geste est écrit dans capa.jsonl. La crontab n'est pas touchée.
#  C. Hermes : rea installé une seule fois (npm, programme direct, chargé à la demande), skills.index_desc_limit 200,
#     modèle du 404 corrigé, 2 tâches cron autonomes en pause jusqu'à jeudi. Preuve : Hermes répond et
#     aucune erreur session.create après le début du lot.
#  D. LiteLLM : banc lu correctement (ligne VERT/ROUGE), recherche des dépendances VIVANTES seulement ; si aucune,
#     copie datée vérifiée puis suppression (oui d'Ocyan 16/12 16:25). Journaux et sauvegardes restent.
#  E. Portable : SSH par 100.64.0.3 ; s'il répond, réglages posés une fois (stratégies) puis Nomad.
#  F. En arrière-plan 25 min : preuve « charge du VPS sous 2 pendant 15 min de suite » + mesure après.
# Ordre : A, B, C, D, E l'un après l'autre (pour ne pas ajouter de charge), F en arrière-plan.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E"
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
S="$E/resume_lot8b.txt"; T0L=$(date +'%F %T'); T0=$(date -u +%FT%TZ)
echo "lot 8b lancé $T0 ; charge $(cut -d' ' -f1-3 /proc/loadavg)" > "$S"
CAPA=~/empire-ia/etat/capa.jsonl; [ -f ~/empire-ia/logs/capa.jsonl ] && CAPA=~/empire-ia/logs/capa.jsonl
capa() { ( flock 9; printf '{"t":"%s","lot":"8b","geste":"%s","cible":"%s","raison":"charge %s sur 2 coeurs, admis_total 0"}\n' \
  "$(date -u +%FT%TZ)" "$1" "$2" "$(cut -d' ' -f1 /proc/loadavg)" >> "$CAPA" ) 9>>"$CAPA.lock"; }

# Processeur consommé par unité, lu dans le journal (systemd écrit « X.service: Consumed 1.2s CPU time » à chaque fin).
conso() { journalctl --user --since "$1" -o cat 2>/dev/null | python3 -c '
import re,sys,collections
t=collections.Counter(); n=collections.Counter()
for l in sys.stdin:
    m=re.match(r"(\S+): Consumed (.+?) CPU time",l)
    if not m: continue
    s=sum(float(v)*{"h":3600,"min":60,"s":1,"ms":1e-3,"us":1e-6}[u] for v,u in re.findall(r"([\d.]+)(min|ms|us|h|s)",m.group(2)))
    t[m.group(1)]+=s; n[m.group(1)]+=1
d=float(sys.argv[1]); tot=sum(t.values())
print("total des unités de l utilisateur : %.0f s de processeur en %.0f min = %.2f cœur en moyenne" % (tot,d/60,tot/d))
for u,s in t.most_common(30): print("%7.1f s  %3d lancements  %5.1f %% d un cœur  %s" % (s,n[u],100*s/d,u))' "$2"; }

mesure() { local O="$E/lot8b_mesure_$1.txt"
  { echo "== mesure $1 $(date -u +%FT%TZ) ; charge $(cut -d' ' -f1-3 /proc/loadavg) ; mémoire libre $(free -m | awk '/^Mem/{print $7}') Mo"
    echo "-- top (2e relevé, 5 s)"; top -b -n 2 -d 5 -w 200 2>/dev/null | awk '/^top -/{n++} n==2' | sed -n '7,32p'
    echo "-- systemd-cgtop (3 relevés de 5 s, trié par processeur)"; timeout 40 systemd-cgtop -b -n 3 -d 5 -c --depth=6 2>&1 | tail -30
    command -v pidstat >/dev/null && { echo "-- pidstat 10 s"; timeout 20 pidstat -u 10 1 2>/dev/null | sort -k8 -nr | head -20; }
    echo "-- processeur par unité sur ${3:-60} min (journal)"; conso "$2" "$(( ${3:-60} * 60 ))"
  } > "$O" 2>&1; }

# ---------- A ----------
mesure avant "-60min" 60
echo "A. mesure avant : $(sed -n 1p "$E/lot8b_mesure_avant.txt" | cut -c1-140)" >> "$S"
sed -n '/processeur par unité/,$p' "$E/lot8b_mesure_avant.txt" | sed -n '2,9p' | sed 's/^/   /' >> "$S"

# ---------- B ----------
DELESTE="geste-capteur ruche-sentinelle alarme-file-gelee kanban-ordres prefect-sonde-departs conscience-disque maillage-etat remediation-runbooks traducteur-suivre coeur-veille sonde-angles-morts moteur-nuit reset-bras-depileur"
METIER="c5-dropship-commandes canal-reponses wow-recus empire-gitops"
D=~/.config/systemd/user; INV="$E/lot8b_inventaire_deplacer.txt"; : > "$INV"
delestage() {
  local t svc n=0
  cat > "$D/ouvriers.slice" <<'EOF'
# Lot 8b (délestage) : tâches métier et GitOps bridées pour laisser le processeur au chemin critique.
[Slice]
CPUQuota=50%
CPUWeight=20
EOF
  for t in $METIER; do
    systemctl --user cat "$t.service" >/dev/null 2>&1 || continue
    mkdir -p "$D/$t.service.d"
    printf '# Lot 8b (délestage)\n[Service]\nSlice=ouvriers.slice\nNice=10\nIOSchedulingClass=idle\n' > "$D/$t.service.d/90-ouvriers.conf"
    capa "bride ouvriers.slice" "$t.service"
  done
  for t in $DELESTE; do
    systemctl --user cat "$t.timer" >/dev/null 2>&1 || { echo "   $t : pas de minuterie à ce nom" >> "$S"; continue; }
    svc=$(systemctl --user show "$t.timer" -p Unit --value)
    printf '%s | %s | %s\n' "$t" "$(systemctl --user show "$t.timer" -p TimersCalendar -p TimersMonotonic --value | tr '\n' ' ' | cut -c1-120)" \
      "$(systemctl --user show "$svc" -p ExecStart --value | grep -o 'argv\[\]=[^;]*' | cut -c8-200)" >> "$INV"
    if systemctl --user is-enabled -q "$t.timer" 2>/dev/null || systemctl --user is-active -q "$t.timer"; then
      systemctl --user disable --now "$t.timer" 2>/dev/null && { capa "arret jusqu a jeudi 07:00" "$t.timer"; n=$((n+1)); }
    fi
  done
  # Retour automatique jeudi 07:00 (heure de Toronto), même si le VPS dormait (Persistent=true).
  mkdir -p ~/.local/bin
  { echo '#!/bin/bash'
    echo '# Écrit par le lot 8b : remet les minuteries délestées et les tâches cron de Hermes le jeudi 17/12 07:00.'
    echo '# Une minuterie déplacée vers la tour par le lot 9 a un marqueur et ne revient PAS sur le VPS.'
    echo "for t in $DELESTE; do"
    echo '  [ -e ~/empire-ia/etat/deplace_tour/$t ] && continue'
    echo '  systemctl --user cat "$t.timer" >/dev/null 2>&1 && systemctl --user enable --now "$t.timer"'
    echo '  ( flock 9; printf "{\"t\":\"%s\",\"lot\":\"8b-reprise\",\"geste\":\"remise\",\"cible\":\"%s.timer\"}\n" "$(date -u +%FT%TZ)" "$t" >> '"$CAPA"' ) 9>>'"$CAPA"'.lock'
    echo 'done'
    echo 'H=~/.local/bin/hermes'
    echo '$H cron resume dad95ff31741; $H cron resume 6f9cb5c2bfcf; $H cron edit 650c455a5dfc --model sonnet'
    echo 'systemctl --user disable empire-reprise-jeudi.timer'
  } > ~/.local/bin/empire-reprise-jeudi; chmod 0755 ~/.local/bin/empire-reprise-jeudi
  printf '[Unit]\nDescription=Lot 8b : fin du délestage (jeudi 17/12 07:00)\n[Service]\nType=oneshot\nExecStart=%%h/.local/bin/empire-reprise-jeudi\n' > "$D/empire-reprise-jeudi.service"
  printf '[Unit]\nDescription=Lot 8b : fin du délestage (jeudi 17/12 07:00)\n[Timer]\nOnCalendar=2026-12-17 07:00:00 America/Toronto\nPersistent=true\n[Install]\nWantedBy=timers.target\n' > "$D/empire-reprise-jeudi.timer"
  systemctl --user daemon-reload
  systemctl --user enable --now empire-reprise-jeudi.timer 2>&1 | tail -1
  echo "B. délestage : $n minuteries arrêtées jusqu'à jeudi 07:00 ; retour prévu : $(systemctl --user show empire-reprise-jeudi.timer -p NextElapseUSecRealtime --value)" >> "$S"
  echo "   bridées dans ouvriers.slice : $(ls -d "$D"/*.service.d/90-ouvriers.conf 2>/dev/null | wc -l) ; contrôleur cpu délégué à l'utilisateur : $(grep -qw cpu /sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/cgroup.controllers 2>/dev/null && echo oui || echo non, seul Nice=10 agit)" >> "$S"
  echo "   inventaire pour le lot 9 (vers la tour) : $INV ($(wc -l < "$INV") lignes)" >> "$S"
}
delestage

# ---------- C ----------
hermes() { local O="$E/lot8b_hermes.txt" H=~/.local/bin/hermes M; : > "$O"
  pkill -u "$(id -u)" -f 'rea-agents@7.1.0 mcp' 2>/dev/null && echo "anciens rea lancés par npx arrêtés" >> "$O"
  nice -n 19 timeout 900 npm i -g --prefix "$HOME/.local" rea-agents@7.1.0 > /tmp/lot8b_npm_$$ 2>&1
  echo "npm install rea-agents 7.1.0 : code $? ; rea --version : $(timeout 60 ~/.local/bin/rea --version 2>&1 | tail -1 | cut -c1-60)" >> "$O"; tail -3 /tmp/lot8b_npm_$$ | cut -c1-160 >> "$O"; rm -f /tmp/lot8b_npm_$$
  ( cd "$G" && nice -n 5 ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps --tags hermes 2>&1 ) > "$E/lot8b_hermes_ansible.log"
  grep -E '^vps +:' "$E/lot8b_hermes_ansible.log" | sed 's/^/Ansible /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot8b_hermes_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"
  grep -A4 '^  rea:' ~/.hermes/config.yaml | tr -s ' \n' ' ' | sed 's/^/config rea : /' | cut -c1-200 >> "$O"; echo >> "$O"
  echo "index_desc_limit : $(grep -E '^\s*index_desc_limit' ~/.hermes/config.yaml | tr -d ' ')" >> "$O"
  # Modèle du 404 : « sonnet » n'existe pas chez agentgateway pendant que Hermes tourne sur GLM (jusqu'à jeudi).
  M=$(curl -s -m 20 http://127.0.0.1:5798/v1/models | python3 -c 'import json,sys; print(" ".join(m.get("id","") for m in json.load(sys.stdin).get("data",[])))' 2>/dev/null)
  if echo " $M " | grep -q ' sonnet '; then echo "sonnet connu d'agentgateway : rien changé" >> "$O"
  else
    $H cron edit 650c455a5dfc --model glm-5-3-flash-uncensored >> "$O" 2>&1 && capa "modele sonnet vers glm-5-3-flash-uncensored jusqu a jeudi" "cron heartbeat-ame"
    $H cron pause dad95ff31741 >> "$O" 2>&1 && capa "pause jusqu a jeudi" "cron strangler-executeur"
    $H cron pause 6f9cb5c2bfcf >> "$O" 2>&1 && capa "pause jusqu a jeudi" "cron approfondissement"
  fi
  echo "hermes mcp test rea : $(timeout 300 $H mcp test rea 2>&1 | tail -3 | tr '\n' ' ' | masque | cut -c1-200)" >> "$O"
  local R; R=$(cd ~ && timeout 300 $H -z "Réponds seulement OK" 2>&1 | tail -2 | tr '\n' ' ' | masque | cut -c1-160)
  echo "Hermes répond (-z) : ${R:-rien}" >> "$O"
  echo "erreurs session.create depuis le début du lot : $(awk -v t="$T0L" '($1" "$2)>=t' ~/.hermes/logs/errors.log 2>/dev/null | grep -c 'session.create')" >> "$O"
  echo "autres erreurs depuis le début du lot :" >> "$O"; awk -v t="$T0L" '($1" "$2)>=t' ~/.hermes/logs/errors.log 2>/dev/null | cut -c1-170 | masque | tail -5 >> "$O"
  echo "C. Hermes :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; }
hermes

# ---------- D ----------
litellm() { local O="$E/lot8b_litellm.txt" V=~/empire-ia/vole/repli_refus.py R RC BANC VIF TGZ; : > "$O"
  R=$(cd ~/empire-ia && timeout 200 python3 "$V" 2>&1); RC=$?
  BANC=$(printf '%s\n' "$R" | grep -E '^(VERT|ROUGE)' | tail -1 | cut -c1-160)
  echo "banc (repli sur refus par agentgateway) : code $RC ; ${BANC:-aucune ligne VERT/ROUGE}" >> "$O"
  # Dépendance VIVANTE = un chemin ou un appel réellement exécuté (pas un commentaire, une copie de travail ou un journal).
  VIF=$( { nice -n 19 grep -rInE 'litellm-glm|^\s*(import|from)\s+litellm' ~/.local/bin ~/.config/systemd/user ~/.hermes/config.yaml ~/.hermes/cron/jobs.json \
            ~/empire-ia/scripts --exclude-dir=tests --exclude-dir=__pycache__ --exclude='*.avant*' --exclude='*.bak*' --exclude='*.new' 2>/dev/null
           crontab -l 2>/dev/null | grep -nE 'litellm' | sed 's/^/crontab:/'; } \
        | grep -E 'empire-ia/litellm-glm|ExecStart|systemctl .*litellm|^\S+:[0-9]+:\s*(import|from)\s+litellm|crontab:' | grep -v ':\s*#' | head -20)
  echo "dépendances vivantes : ${VIF:-aucune}" | tr '\n' ' ' | cut -c1-900 >> "$O"; echo >> "$O"
  echo "à réécrire avant toute installation (pas installé) : ~/empire-ia/cache/nouveau/claude-empire.new lit litellm-glm/config.yaml" >> "$O"
  if [ ! -d ~/empire-ia/litellm-glm ]; then echo "LiteLLM déjà absent" >> "$O"
  elif [ -n "$VIF" ] || ! echo "$BANC" | grep -q '^VERT'; then echo "LITELLM GARDÉ (rien supprimé)" >> "$O"
  elif ! systemctl --user is-active -q agentgateway; then echo "LITELLM GARDÉ : agentgateway inactif" >> "$O"
  else
    mkdir -p ~/sauvegardes; TGZ=~/sauvegardes/litellm-glm-$(date +%Y%m%d-%H%M).tar.gz
    tar -czf "$TGZ" -C ~ empire-ia/litellm-glm $( [ -f ~/.config/systemd/user/litellm-glm.service ] && echo .config/systemd/user/litellm-glm.service ) 2>>"$O"
    if tar -tzf "$TGZ" 2>/dev/null | grep -q 'litellm-glm/config.yaml'; then
      echo "copie datée : $TGZ ($(du -h "$TGZ" | cut -f1))" >> "$O"
      systemctl --user disable --now litellm-glm.service 2>/dev/null
      rm -f -- /home/godadmin/.config/systemd/user/litellm-glm.service
      rm -rf -- /home/godadmin/empire-ia/litellm-glm
      systemctl --user daemon-reload; capa "suppression (copie $TGZ)" "litellm-glm"
      echo "LITELLM SUPPRIMÉ $(date +%T) (retour : tar -xzf $TGZ -C ~ puis systemctl --user daemon-reload)" >> "$O"
    else echo "LITELLM GARDÉ : copie illisible" >> "$O"; fi
  fi
  echo "D. LiteLLM :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; }
litellm

# ---------- E ----------
portable() { local O="$E/lot8b_portable.txt" K=~/.ssh/empire_portable; : > "$O"
  if timeout 10 bash -c '</dev/tcp/100.64.0.3/22' 2>/dev/null; then echo "port 22 ouvert sur 100.64.0.3" >> "$O"
  else echo "port 22 FERMÉ sur 100.64.0.3 (pare-feu ou sshd arrêté)" >> "$O"; echo "E. portable :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; return; fi
  echo "ssh : $(timeout 40 ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=15 -o StrictHostKeyChecking=accept-new ocyan@100.64.0.3 'echo ok' 2>&1 | tail -1 | cut -c1-140)" >> "$O"
  if grep -q '^ssh : ok' "$O"; then
    ( cd "$G" && nice -n 5 ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags reglages_appareil,portable 2>&1 ) > "$E/lot8b_portable_ansible.log"
    grep -E '^portable +:' "$E/lot8b_portable_ansible.log" | sed 's/^/Ansible /' >> "$O"
    grep -E '^(fatal|failed):' -A2 "$E/lot8b_portable_ansible.log" | head -8 | masque | cut -c1-220 >> "$O"
    grep -E 'changed: \[portable\]' -B1 "$E/lot8b_portable_ansible.log" | grep -E '^TASK' | sed 's/^TASK /réglé : /' | cut -c1-140 | head -15 >> "$O"
  fi
  echo "E. portable :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; }
portable

# ---------- énergie (étape 2 du bloc d'Ocyan) : où la date de retour du quota 2026-12-10 est écrite ----------
echo "énergie : fichiers qui écrivent encore 2026-12-10 : $(grep -rlE '2026-12-10' ~/empire-ia/scripts ~/.local/bin ~/empire-ia/config 2>/dev/null | xargs -r grep -liE 'energie|quota|reset' | head -5 | tr '\n' ' ')" >> "$S"

# ---------- registre (étape 3 du bloc d'Ocyan) ----------
cp "$G/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md && echo "registre posé : $(grep -c '^| [0-9]' ~/empire-ia/etat/registre_modules.md) modules (lignes 316 délestage, 317 mesure par unité)" >> "$S"

# ---------- F : preuve en arrière-plan ----------
P="$E/lot8b_preuve.txt"; : > "$P"
declare -f conso mesure > "$E/.lot8b_fonctions.sh"
nohup bash -c '
P='"$P"'; E='"$E"'; ET=$E/admission/srv1928513/etat.json; ok=0; best=0
for i in $(seq 1 25); do
  sleep 60
  c=$(cut -d" " -f2 /proc/loadavg)
  a=$(python3 -c "import json; d=json.load(open(\"$ET\")); print(d.get(\"charge5\",\"?\"), d.get(\"admis_total\",\"?\"))" 2>/dev/null)
  echo "$(date +%T) charge5 /proc=$c ; garde (charge5 admis_total)=$a" >> "$P"
  if awk -v c="$c" "BEGIN{exit !(c<2)}"; then ok=$((ok+1)); else ok=0; fi; [ $ok -gt $best ] && best=$ok
  [ $i -eq 6 ] && ( . $E/.lot8b_fonctions.sh; mesure apres -5min 5 ) 2>/dev/null
done
adm=$(python3 -c "import json; print(json.load(open(\"$ET\")).get(\"admis_total\",0))" 2>/dev/null)
if [ $best -ge 15 ] && [ "${adm:-0}" != "0" ]; then v="PREUVE VERTE : charge sous 2 pendant $best min de suite, admis_total=$adm"
else v="PREUVE PAS ENCORE : plus longue série sous 2 = $best min, admis_total=${adm:-?}"; fi
echo "$v" >> "$P"
printf "\n## %s lot 8b délestage (GitOps)\n- %s\n- charge maintenant : %s ; mémoire libre %s Mo\n- détail : etat/resume_lot8b.txt, etat/lot8b_preuve.txt, etat/lot8b_mesure_avant.txt et _apres.txt\n" \
  "$(date -u +%FT%TZ)" "$v" "$(cut -d" " -f1-3 /proc/loadavg)" "$(free -m | awk "/^Mem/{print \$7}")" >> ~/empire-ia/JOURNAL.md
echo "F. $v" >> $E/resume_lot8b.txt
' > /dev/null 2>&1 &
disown
echo "F. preuve en cours en arrière-plan (25 min) : $P" >> "$S"
echo "lot 8b fini (sauf la preuve) $(date -u +%FT%TZ) ; charge $(cut -d' ' -f1-3 /proc/loadavg)" >> "$S"
cat "$S"
