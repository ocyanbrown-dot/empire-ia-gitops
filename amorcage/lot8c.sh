# Lot 8c (16/12, urgent) : la vraie source de la charge du VPS, puis le ménage laissé par le lot 8b.
# Lu dans le lot 8b : prefect-server.service a été relancé 36 fois en 1 h sur le VPS, alors que le lot 7 l'avait arrêté
# (le serveur Prefect tourne sur la tour ; le VPS passe par le tunnel prefect-vers-tour, port 4200).
#  A. Mesure par unité, avant (le compte « Consumed » corrigé : une unité en boucle n'est plus comptée plusieurs fois).
#  B. Prefect : qui le relance (écrit), copie de l'unité gardée, arrêt, unité MASQUÉE (plus rien ne peut la relancer),
#     tunnel vers la tour vérifié (santé 4200). Le rôle prefect_serveur garde ce masque à chaque passage d'Ansible.
#  C. Règle d'Ocyan 16/12 17:57 « ATTENTION a bien utiliser glm flash et non le gros modele » : tout appel qui vise
#     encore glm-5-3-uncensored passe à glm-5-3-flash-uncensored (copie .avant-flash-8c de chaque fichier touché),
#     y compris le banc du repli sur refus et les tâches cron de Hermes. Les fichiers qui DÉFINISSENT les routes
#     (yaml d'agentgateway) ne sont pas touchés, seulement listés.
#  D. Banc du repli sur refus, en flash.
#  E. claude-empire (lignes 155 et 862) et cache/nouveau/claude-empire.new : lisent la config d'agentgateway au lieu
#     de celle de LiteLLM (copie .avant-8c, contrôle de syntaxe, retour automatique si la syntaxe casse).
#  F. LiteLLM : si le banc est VERT et que plus rien de vivant ne lit litellm-glm : copie datée dans ~/sauvegardes,
#     puis suppression (oui d'Ocyan 16/12 16:25). Journaux et sauvegardes restent.
#  G. Hermes : clé fixe et publique pour le fournisseur Ghost (agentgateway n'en demande pas), limite de MEMORY.md
#     élargie à 4 000 (rien effacé), origine du 404 relue.
#  H. Énergie : budget_energie.py annonçait le reset au 2026-12-10 ; constante au 2026-12-17 07:00 et report
#     automatique d'une semaine quand la date est passée (pour que ça ne revienne plus).
#  I. Registre et doctrine : « GLM = toujours flash sauf demande explicite d'Ocyan » ; décisions d'Ocyan 17:53.
#  J. aide : quelle unité la lance (la ligne sudo pour la passer la nuit est écrite à part, rien n'est fait ici).
#  K. En arrière-plan 25 min : preuve « charge sous 2 pendant 15 min de suite », admis_total, zéro relance Prefect.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E" ~/sauvegardes/systemd
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|master_key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"')]+/\1***/Ig'; }
S="$E/resume_lot8c.txt"; T0L=$(date +'%F %T'); T0=$(date -u +%FT%TZ); TJ=$(date +'%F %T')
echo "lot 8c lancé $T0 ; charge $(cut -d' ' -f1-3 /proc/loadavg)" > "$S"
CAPA=~/empire-ia/etat/capa.jsonl; [ -f ~/empire-ia/logs/capa.jsonl ] && CAPA=~/empire-ia/logs/capa.jsonl
capa() { ( flock 9; printf '{"t":"%s","lot":"8c","geste":"%s","cible":"%s","raison":"%s","charge1":"%s"}\n' \
  "$(date -u +%FT%TZ)" "$1" "$2" "${3:-voir resume_lot8c.txt}" "$(cut -d' ' -f1 /proc/loadavg)" >> "$CAPA" ) 9>>"$CAPA.lock"; }
GROS=glm-5-3-uncensored; FLASH=glm-5-3-flash-uncensored

# Processeur par unité lu dans le journal. Correction du lot 8c : quand une unité redémarre en boucle, systemd écrit
# un total qui grandit à chaque fin (il cumule) ; on compte alors seulement les écarts, sinon on compte double.
conso() { journalctl --user --since "$1" -o cat 2>/dev/null | python3 -c '
import re,sys,collections
v=collections.defaultdict(list)
for l in sys.stdin:
    m=re.match(r"(\S+): Consumed (.+?) CPU time",l)
    if not m: continue
    v[m.group(1)].append(sum(float(a)*{"h":3600,"min":60,"s":1,"ms":1e-3,"us":1e-6}[u] for a,u in re.findall(r"([\d.]+)(min|ms|us|h|s)",m.group(2))))
t={}; boucle=set()
for u,x in v.items():
    if len(x)>=3 and all(b>=a for a,b in zip(x,x[1:])): t[u]=x[-1]-x[0]+x[0]/len(x); boucle.add(u)
    else: t[u]=sum(x)
d=float(sys.argv[1]); tot=sum(t.values())
print("total : %.0f s de processeur en %.0f min = %.2f cœur en moyenne (2 cœurs au VPS)" % (tot,d/60,tot/d))
for u,s in sorted(t.items(),key=lambda z:-z[1])[:25]:
    print("%7.1f s  %3d fins  %5.1f %% d un cœur  %s%s" % (s,len(v[u]),100*s/d,u,"  (cumul en boucle, écarts seulement)" if u in boucle else ""))' "$2"; }
mesure() { local O="$E/lot8c_mesure_$1.txt"
  { echo "== mesure $1 $(date -u +%FT%TZ) ; charge $(cut -d' ' -f1-3 /proc/loadavg) ; mémoire libre $(free -m | awk '/^Mem/{print $7}') Mo"
    echo "-- top (2e relevé, 5 s)"; top -b -n 2 -d 5 -w 200 2>/dev/null | awk '/^top -/{n++} n==2' | sed -n '7,26p'
    echo "-- processus en attente du disque (état D, comptés dans la charge)"; ps -eo stat,pid,user,comm | awk '$1 ~ /^D/' | head -10
    echo "-- processeur par unité sur ${3} min (journal)"; conso "$2" "$(( $3 * 60 ))"
  } > "$O" 2>&1; }

# ---------- A ----------
mesure avant "-30min" 30
echo "A. avant : $(sed -n 1p "$E/lot8c_mesure_avant.txt" | cut -c1-150)" >> "$S"
sed -n '/processeur par unité/,$p' "$E/lot8c_mesure_avant.txt" | sed -n '2,8p' | sed 's/^/   /' >> "$S"

# ---------- B : Prefect du VPS ----------
prefect() { local O="$E/lot8c_prefect.txt" U=prefect-server.service F N0 N1 H; : > "$O"
  echo "== qui le relance (avant le geste)" >> "$O"
  systemctl --user show $U -p UnitFileState -p ActiveState -p Restart -p NRestarts -p TriggeredBy -p WantedBy -p RequiredBy -p FragmentPath -p ExecMainStatus >> "$O" 2>&1
  journalctl --user -u $U --since -60min -o short-iso 2>/dev/null | grep -E 'Start|Stopp|exit|code=|Failed|address|4200' | tail -12 | masque | cut -c1-200 >> "$O"
  echo "-- unités, scripts et crontab qui le nomment :" >> "$O"
  nice -n 19 grep -rlE 'prefect-server' ~/.config/systemd/user ~/.local/bin ~/empire-ia/scripts ~/empire-ia/runbooks ~/.hermes/cron/jobs.json 2>/dev/null \
    | grep -vE '\.avant|\.bak|/prefect-server\.service$' | head -12 >> "$O"
  crontab -l 2>/dev/null | grep -n 'prefect' >> "$O"
  N0=$(journalctl --user -u $U --since -60min -o cat 2>/dev/null | grep -c '^Started')
  F=$(systemctl --user show $U -p FragmentPath --value)
  [ -n "$F" ] && [ -f "$F" ] && [ ! -L "$F" ] && { [ -e ~/sauvegardes/systemd/prefect-server.service.avant-8c ] || cp "$F" ~/sauvegardes/systemd/prefect-server.service.avant-8c; }
  systemctl --user disable --now $U >> "$O" 2>&1
  pkill -u "$(id -u)" -f 'prefect server start' 2>/dev/null
  if [ -f ~/sauvegardes/systemd/prefect-server.service.avant-8c ] && [ "${F#$HOME/.config/systemd/user/}" != "$F" ] && [ ! -L "$F" ]; then rm -f -- "$F"; fi
  systemctl --user daemon-reload; systemctl --user mask $U >> "$O" 2>&1
  capa "arret, desactivation et masque (copie ~/sauvegardes/systemd)" "$U" "relance 36 fois par heure sur le VPS alors que le serveur Prefect est sur la tour depuis le lot 7"
  systemctl --user is-active -q prefect-vers-tour.service || systemctl --user restart prefect-vers-tour.service
  sleep 5; H=$(curl -s -m 15 -o /dev/null -w '%{http_code}' http://127.0.0.1:4200/api/health)
  [ "$H" = 200 ] || { systemctl --user restart prefect-vers-tour.service; sleep 8; H=$(curl -s -m 15 -o /dev/null -w '%{http_code}' http://127.0.0.1:4200/api/health); }
  echo "== après : état $(systemctl --user is-enabled $U 2>&1) / $(systemctl --user is-active $U 2>&1) ; tunnel prefect-vers-tour $(systemctl --user is-active prefect-vers-tour.service) ; santé du serveur de la tour par 4200 : HTTP $H" >> "$O"
  echo "B. Prefect du VPS : $N0 démarrages dans la dernière heure ; maintenant $(systemctl --user is-enabled $U 2>&1) et $(systemctl --user is-active $U 2>&1) ; tunnel vers la tour $(systemctl --user is-active prefect-vers-tour.service), santé 4200 HTTP $H" >> "$S"
  sed -n '/qui le nomment/,/== après/p' "$O" | sed '1d;$d' | sed 's/^/   le nomme : /' | head -8 >> "$S"
  grep -E '^(Restart|NRestarts|TriggeredBy|WantedBy)=' "$O" | tr '\n' ' ' | sed 's/^/   avant : /' | cut -c1-220 >> "$S"; echo >> "$S"; }
prefect

# ---------- C : GLM toujours flash ----------
flash() { local O="$E/lot8c_flash.txt" M f n=0; : > "$O"
  M=$(curl -s -m 20 http://127.0.0.1:5798/v1/models | python3 -c 'import json,sys; print(" ".join(m.get("id","") for m in json.load(sys.stdin).get("data",[])))' 2>/dev/null)
  echo "modèles servis par agentgateway : ${M:-illisible}" >> "$O"
  if ! echo " $M " | grep -q " $FLASH "; then echo "C. GLM flash : $FLASH absent d'agentgateway, rien changé" >> "$S"; cat "$O" | sed 's/^/   /' >> "$S"; return; fi
  for f in $(nice -n 19 grep -rlI "$GROS" ~/empire-ia/vole ~/empire-ia/scripts ~/empire-ia/porte ~/empire-ia/config ~/.hermes/agent-hooks ~/.hermes/plugins ~/.hermes/hooks ~/.local/bin \
             --exclude-dir=tests --exclude-dir=__pycache__ --exclude-dir=node_modules --exclude-dir=.git --exclude='*.avant*' --exclude='*.bak*' \
             --exclude='*.jsonl' --exclude='*.log' --exclude='*.md' --exclude='*.pyc' 2>/dev/null); do
    case "$f" in *.yaml|*.yml|*.toml|*.hcl) echo "définition laissée telle quelle (route) : $f" >> "$O"; continue;; esac
    grep -qi 'agentgateway' <<<"$f" && { echo "laissé (agentgateway) : $f" >> "$O"; continue; }
    cp -p "$f" "$f.avant-flash-8c" && sed -i "s/$GROS/$FLASH/g" "$f"
    if [[ "$f" == *.py ]] && ! python3 -m py_compile "$f" 2>/dev/null; then cp -p "$f.avant-flash-8c" "$f"; echo "REMIS (syntaxe) : $f" >> "$O"; continue; fi
    if [[ "$f" == *.json ]] && ! python3 -m json.tool "$f" >/dev/null 2>&1; then cp -p "$f.avant-flash-8c" "$f"; echo "REMIS (json) : $f" >> "$O"; continue; fi
    echo "passé au flash : $f ($(grep -c "$FLASH" "$f") endroits)" >> "$O"; capa "gros modele vers flash (copie .avant-flash-8c)" "$f" "regle Ocyan 16/12 17:57 glm flash et non le gros modele"; n=$((n+1))
  done
  # Tâches cron de Hermes : par la commande de Hermes, pas en écrivant son fichier pendant qu'il tourne.
  for j in $(python3 -c '
import json,os,sys
d=json.load(open(os.path.expanduser("~/.hermes/cron/jobs.json")))
def w(x):
    if isinstance(x,dict):
        if x.get("model")==sys.argv[1] and x.get("id"): print(x["id"])
        for v in x.values(): w(v)
    elif isinstance(x,list):
        for v in x: w(v)
w(d)' "$GROS" 2>/dev/null); do
    ~/.local/bin/hermes cron edit "$j" --model "$FLASH" >> "$O" 2>&1 && { echo "cron $j passé au flash" >> "$O"; capa "gros modele vers flash" "cron hermes $j" "regle Ocyan 16/12 17:57"; n=$((n+1)); }
  done
  echo "C. GLM flash (règle d'Ocyan 17:57) : $n endroits passés de $GROS à $FLASH" >> "$S"; sed 's/^/   /' "$O" | cut -c1-200 | head -25 >> "$S"
  echo "   restent qui nomment le gros modèle (hors copies et journaux) : $(nice -n 19 grep -rlI "$GROS" ~/empire-ia/vole ~/empire-ia/scripts ~/.hermes/agent-hooks ~/.hermes/plugins ~/.local/bin ~/.hermes/cron/jobs.json --exclude-dir=tests --exclude-dir=__pycache__ --exclude='*.avant*' --exclude='*.bak*' --exclude='*.jsonl' --exclude='*.log' --exclude='*.md' 2>/dev/null | head -8 | tr '\n' ' ')" >> "$S"; }
flash

# ---------- D : banc du repli sur refus, en flash ----------
V=~/empire-ia/vole/repli_refus.py; BANC=""
banc() { local R; R=$(cd ~/empire-ia && REPLI_REFUS_MODELE=$FLASH timeout 200 python3 "$V" 2>&1); printf '%s\n' "$R" | grep -E '^(VERT|ROUGE)' | tail -1 | cut -c1-170; }
BANC=$(banc); echo "$BANC" | grep -q '^VERT' || { sleep 60; BANC="$(banc) (2e essai)"; }
echo "D. banc du repli sur refus (flash) : ${BANC:-aucune ligne VERT/ROUGE}" >> "$S"

# ---------- E : claude-empire lit agentgateway, plus LiteLLM ----------
AGWC=$(systemctl --user show agentgateway.service -p ExecStart --value 2>/dev/null | grep -oE '(/|~)[^ ;]*\.(ya?ml|json)' | head -1)
claude_empire() { local O="$E/lot8c_claude_empire.txt" f; : > "$O"
  echo "config d'agentgateway lue dans son unité : ${AGWC:-introuvable}" >> "$O"
  for f in ~/.local/bin/claude-empire ~/empire-ia/cache/nouveau/claude-empire.new; do
    [ -f "$f" ] || { echo "absent : $f" >> "$O"; continue; }
    echo "== $f ($(head -1 "$f" | cut -c1-40)) avant :" >> "$O"
    grep -n 'litellm-glm' "$f" | masque | cut -c1-230 >> "$O"
    grep -q 'litellm-glm/config.yaml' "$f" || { echo "déjà sans litellm-glm" >> "$O"; continue; }
    cp -p "$f" "$f.avant-8c"
    python3 - "$f" "$AGWC" <<'PY'
import sys
f, agw = sys.argv[1], sys.argv[2]
s = open(f, encoding="utf-8").read()
vieux = 'open(os.path.expanduser("~/empire-ia/litellm-glm/config.yaml"))'
neuf = ('(open(os.path.expanduser("%s")) if os.path.exists(os.path.expanduser("%s")) else iter(()))' % (agw, agw)) if agw else 'iter(())'
print("remplacements :", s.count(vieux))
open(f, "w", encoding="utf-8").write(s.replace(vieux, neuf))
PY
    local ok=1
    case "$(head -1 "$f")" in *python*) python3 -m py_compile "$f" 2>>"$O" || ok=0;; *) bash -n "$f" 2>>"$O" || ok=0;; esac
    if [ $ok = 1 ]; then echo "après : $(grep -c 'litellm-glm' "$f") mention(s) de litellm-glm ; appels vers 4000 (ancien LiteLLM) : $(grep -cE '127\.0\.0\.1:4000|localhost:4000' "$f")" >> "$O"
      capa "lit la config agentgateway au lieu de litellm-glm (copie .avant-8c)" "$f"
    else cp -p "$f.avant-8c" "$f"; echo "REMIS tel quel : la syntaxe cassait" >> "$O"; fi
  done
  echo "E. claude-empire :" >> "$S"; grep -vE '^\s*[0-9]+:' "$O" | sed 's/^/   /' | cut -c1-200 >> "$S"; }
claude_empire

# ---------- F : LiteLLM ----------
litellm() { local O="$E/lot8c_litellm.txt" VIF TGZ X; : > "$O"
  X=$(systemctl --user show litellm-glm.service -p ExecStart --value 2>/dev/null | grep -oE '/[^ ;]*' | head -1)
  echo "programme lancé par l'unité litellm-glm : ${X:-aucun}" >> "$O"
  VIF=$( { nice -n 19 grep -rInE 'litellm-glm|^\s*(import|from)\s+litellm' ~/.local/bin ~/.config/systemd/user ~/.hermes/config.yaml ~/.hermes/cron/jobs.json \
            ~/empire-ia/scripts ~/empire-ia/vole --exclude-dir=tests --exclude-dir=__pycache__ --exclude='*.avant*' --exclude='*.bak*' --exclude='*.new' \
            --exclude='litellm-glm.service' 2>/dev/null
           crontab -l 2>/dev/null | grep -nE 'litellm' | sed 's/^/crontab:/'; } \
        | grep -E 'empire-ia/litellm-glm|ExecStart|systemctl .*litellm|^\S+:[0-9]+:\s*(import|from)\s+litellm|crontab:' | grep -v ':\s*#' | head -20)
  echo "dépendances vivantes : ${VIF:-aucune}" | tr '\n' ' ' | masque | cut -c1-900 >> "$O"; echo >> "$O"
  if [ ! -d ~/empire-ia/litellm-glm ]; then echo "LiteLLM déjà absent" >> "$O"
  elif [ -n "$VIF" ] || ! echo "$BANC" | grep -q '^VERT'; then echo "LITELLM GARDÉ (rien supprimé)" >> "$O"
  elif ! systemctl --user is-active -q agentgateway; then echo "LITELLM GARDÉ : agentgateway inactif" >> "$O"
  else
    TGZ=~/sauvegardes/litellm-glm-$(date +%Y%m%d-%H%M).tar.gz
    tar -czf "$TGZ" -C ~ empire-ia/litellm-glm $( [ -f ~/.config/systemd/user/litellm-glm.service ] && echo .config/systemd/user/litellm-glm.service ) 2>>"$O"
    if tar -tzf "$TGZ" 2>/dev/null | grep -q 'litellm-glm/config.yaml'; then
      echo "copie datée : $TGZ ($(du -h "$TGZ" | cut -f1))" >> "$O"
      systemctl --user disable --now litellm-glm.service 2>/dev/null
      rm -f -- /home/godadmin/.config/systemd/user/litellm-glm.service
      rm -rf -- /home/godadmin/empire-ia/litellm-glm
      systemctl --user daemon-reload; capa "suppression (copie $TGZ)" "litellm-glm" "oui d Ocyan 16/12 16:25, banc flash VERT, plus aucune dependance vivante"
      echo "LITELLM SUPPRIMÉ $(date +%T) (retour : tar -xzf $TGZ -C ~ puis systemctl --user daemon-reload)" >> "$O"
      case "$X" in /home/godadmin/empire-ia/litellm-glm/*|"") ;; *) echo "à noter : l'unité lançait $X, hors du dossier supprimé (laissé)" >> "$O";; esac
    else echo "LITELLM GARDÉ : copie illisible" >> "$O"; fi
  fi
  echo "F. LiteLLM :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; }
litellm

# ---------- G : Hermes ----------
hermes() { local O="$E/lot8c_hermes.txt" H=~/.local/bin/hermes T1 R; : > "$O"
  ( cd "$G" && nice -n 5 ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps --tags hermes,prefect 2>&1 ) > "$E/lot8c_ansible.log"
  grep -E '^vps +:' "$E/lot8c_ansible.log" | sed 's/^/Ansible (hermes, prefect) /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot8c_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"
  echo "memory_char_limit : $(grep -E '^\s*memory_char_limit' ~/.hermes/config.yaml | tr -d ' ') ; MEMORY.md : $(wc -m < ~/.hermes/memories/MEMORY.md 2>/dev/null) caractères" >> "$O"
  echo "fournisseurs avec une clé fixe : $(python3 -c 'import yaml,os; p=yaml.safe_load(open(os.path.expanduser("~/.hermes/config.yaml"))).get("providers",{}); print(" ".join(k for k,v in p.items() if v.get("api_key")))' 2>/dev/null)" >> "$O"
  echo "derniers 404 avant le lot : $(grep -E 'model=.*404|Model not found' ~/.hermes/logs/errors.log 2>/dev/null | grep -oE '^[0-9-]+ [0-9:]+|model=[^ ]+' | paste - - 2>/dev/null | tail -3 | tr '\n' ' ')" >> "$O"
  T1=$(date +'%F %T'); R=$(cd ~ && timeout 300 $H -z "Réponds seulement OK" 2>&1 | tail -2 | tr '\n' ' ' | masque | cut -c1-160)
  echo "Hermes répond (-z) : ${R:-rien}" >> "$O"
  echo "depuis ce test : 404 $(awk -v t="$T1" '($1" "$2)>=t' ~/.hermes/logs/errors.log 2>/dev/null | grep -c 'Model not found') ; avertissement Ghost sans clé $(awk -v t="$T1" '($1" "$2)>=t' ~/.hermes/logs/errors.log 2>/dev/null | grep -c 'no resolvable api_key') ; MEMORY.md trop long $(awk -v t="$T1" '($1" "$2)>=t' ~/.hermes/logs/errors.log 2>/dev/null | grep -c 'exceeds its char limit')" >> "$O"
  echo "G. Hermes :" >> "$S"; sed 's/^/   /' "$O" | cut -c1-230 >> "$S"; }
hermes

# ---------- H : énergie, date du reset ----------
energie() { local O="$E/lot8c_energie.txt" B=~/empire-ia/scripts/budget_energie.py AV AP; : > "$O"
  AV=$(cd ~/empire-ia && timeout 120 python3 "$B" --json --sans-ecriture 2>&1 | grep -oE '"(reset|source_reset)": *"[^"]*"' | head -2 | cut -d'"' -f4 | tr '\n' ' ')
  echo "avant : reset $AV" >> "$O"
  if grep -q '2026-12-10T07:00:00-05:00' "$B"; then
    cp -p "$B" "$B.avant-8c"
    python3 - "$B" <<'PY'
import sys
f = sys.argv[1]; s = open(f, encoding="utf-8").read()
s = s.replace('RESET_DEFAUT = "2026-12-10T07:00:00-05:00"', 'RESET_DEFAUT = "2026-12-17T07:00:00-05:00"   # lot 8c : vrai reset (Ocyan), reporte de 7 j quand il est passe')
ancre = "    # meme semaine = meme reset\n"
ajout = ("    # lot 8c : une date de reset deja passee est reportee de semaine en semaine (la ligne energie ne revient plus au 2026-12-10)\n"
         "    while reset < now: reset, source_reset = reset + datetime.timedelta(days=7), source_reset + \" +7 j\"\n")
if ancre in s and "lot 8c : une date de reset" not in s: s = s.replace(ancre, ajout + ancre, 1)
open(f, "w", encoding="utf-8").write(s)
PY
    AP=$(cd ~/empire-ia && timeout 120 python3 "$B" --json --sans-ecriture 2>&1 | grep -oE '"(reset|source_reset)": *"[^"]*"' | head -2 | cut -d'"' -f4 | tr '\n' ' ')
    if python3 -m py_compile "$B" && echo "$AP" | grep -q '^2026-12-17'; then echo "après : reset $AP" >> "$O"; capa "date de reset 2026-12-10 vers 2026-12-17 et report hebdomadaire (copie .avant-8c)" "$B"
    else cp -p "$B.avant-8c" "$B"; echo "REMIS tel quel : après le changement, le calcul donnait « $AP »" >> "$O"; fi
  else echo "constante déjà changée" >> "$O"; fi
  for t in test_regle_energie test_bascule_quota; do
    [ -f ~/empire-ia/scripts/tests/$t.py ] && echo "$t : $(cd ~/empire-ia/scripts && timeout 120 python3 -m pytest -q tests/$t.py 2>&1 | tail -1 | cut -c1-120)" >> "$O"
  done
  echo "pupitre_glm.py : 2026-12-10 n'y est que dans un commentaire (date d'un ordre d'Ocyan), rien à changer" >> "$O"
  echo "H. énergie :" >> "$S"; sed 's/^/   /' "$O" >> "$S"; }
energie

# ---------- I : registre et doctrine ----------
cp "$G/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md && echo "I. registre posé : $(grep -c '^| [0-9]' ~/empire-ia/etat/registre_modules.md) modules" >> "$S"
REG="- $(date +%F) (lot 8c) RÈGLE d'Ocyan 16/12 17:57 UTC « ATTENTION a bien utiliser glm flash et non le gros modele » : GLM = toujours glm-5-3-flash-uncensored, sauf demande explicite d'Ocyan."
for f in ~/empire-ia/DECISIONS.md ~/empire-ia/TES-PAROLES-EN-ACTE.md; do
  [ -f "$f" ] && ! grep -q 'glm flash et non le gros modele' "$f" && printf '\n%s\n' "$REG" >> "$f" && echo "   doctrine écrite dans $(basename "$f")" >> "$S"
done

# ---------- J : aide ----------
aide_unite() { local P U
  P=$(pgrep -x aide | head -1); U=$( [ -n "$P" ] && ps -o unit= -p "$P" 2>/dev/null | tr -d ' ')
  { echo "aide : pid ${P:-aucun} ; unité ${U:-inconnue} ; temps processeur $( [ -n "$P" ] && ps -o time= -p "$P" | tr -d ' ')"
    systemctl list-timers --all --no-pager 2>/dev/null | grep -i aide
    systemctl cat dailyaidecheck.timer 2>/dev/null | grep -E '^(OnCalendar|RandomizedDelaySec|Persistent)'
  } > "$E/lot8c_aide.txt"
  echo "J. $(head -1 "$E/lot8c_aide.txt") ; minuterie : $(systemctl list-timers --all --no-pager 2>/dev/null | grep -io '[a-z-]*aide[a-z-]*\.timer' | head -1)" >> "$S"; }
aide_unite

# ---------- K : preuve en arrière-plan ----------
P="$E/lot8c_preuve.txt"; : > "$P"
declare -f conso mesure > "$E/.lot8c_fonctions.sh"
nohup bash -c '
P='"$P"'; E='"$E"'; ET=$E/admission/srv1928513/etat.json; ok=0; best=0
for i in $(seq 1 25); do
  sleep 60
  c=$(cut -d" " -f2 /proc/loadavg)
  a=$(python3 -c "import json; d=json.load(open(\"$ET\")); print(d.get(\"mesures\",{}).get(\"charge5\",\"?\"), d.get(\"decision\",\"?\"), d.get(\"admis_total\",\"?\"))" 2>/dev/null)
  echo "$(date +%T) charge5 /proc=$c ; garde (charge5 décision admis_total)=$a ; démarrages prefect-server depuis le lot : $(journalctl --user -u prefect-server.service --since "'"$TJ"'" -o cat 2>/dev/null | grep -c "^Started")" >> "$P"
  if awk -v c="$c" "BEGIN{exit !(c<2)}"; then ok=$((ok+1)); else ok=0; fi; [ $ok -gt $best ] && best=$ok
  [ $i -eq 8 ] && ( . $E/.lot8c_fonctions.sh; mesure apres -6min 6 ) 2>/dev/null
done
adm=$(python3 -c "import json; print(json.load(open(\"$ET\")).get(\"admis_total\",0))" 2>/dev/null)
ag=$(systemctl --user is-active agentgateway.service)
if [ $best -ge 15 ] && [ "${adm:-0}" != "0" ] && [ "$ag" = active ]; then v="PREUVE VERTE : charge sous 2 pendant $best min de suite, admis_total=$adm, agentgateway $ag"
else v="PREUVE PAS ENCORE : plus longue série sous 2 = $best min, admis_total=${adm:-?}, agentgateway $ag"; fi
echo "$v" >> "$P"
printf "\n## %s lot 8c Prefect du VPS masqué, GLM flash (GitOps)\n- %s\n- charge maintenant : %s ; mémoire libre %s Mo\n- détail : etat/resume_lot8c.txt, etat/lot8c_preuve.txt, etat/lot8c_mesure_avant.txt et _apres.txt\n" \
  "$(date -u +%FT%TZ)" "$v" "$(cut -d" " -f1-3 /proc/loadavg)" "$(free -m | awk "/^Mem/{print \$7}")" >> ~/empire-ia/JOURNAL.md
echo "K. $v" >> $E/resume_lot8c.txt
' > /dev/null 2>&1 &
disown
echo "K. preuve en cours en arrière-plan (25 min) : $P" >> "$S"
echo "lot 8c fini (sauf la preuve) $(date -u +%FT%TZ) ; charge $(cut -d' ' -f1-3 /proc/loadavg)" >> "$S"
cat "$S"
