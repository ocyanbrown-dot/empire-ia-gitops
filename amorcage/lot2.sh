# Lot 2 : preuves pour les questions d'Ocyan (15/12 23:31), 7 chantiers en parallèle, LECTURE SEULE.
# Rien n'est arrêté, retiré ni changé, sauf une chose : le connecteur de lecture (Cloudfare MPC, port 8765) est relancé
# s'il est une unité utilisateur, parce qu'il renvoie « Internal server error » sur toutes les lectures depuis 23:20 UTC.
# Chaque chantier écrit etat/lot2_<nom>.txt ; résumé : etat/resume_lot2.txt.
E=~/empire-ia/etat; V=~/empire-ia/vole; RES="$E/resume_lot2.txt"
echo "lot 2 lancé $(date -u +%FT%TZ)" > "$RES"
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
quand() { for f in "$@"; do [ -e "$f" ] && echo "  $f : modifié $(date -d @"$(stat -c %Y "$f")" '+%F %T %Z'), $(stat -c %s "$f") o" || echo "  $f : absent"; done; }
unite() { # unite <motif> : unités utilisateur et système qui contiennent le motif, avec dernier départ et 8 dernières lignes de journal
  for s in --user ""; do systemctl $s list-unit-files --no-legend 2>/dev/null | awk '{print $1}' | grep -iE "$1" | while read -r u; do
    echo "  [$([ -n "$s" ] && echo user || echo système)] $u : $(systemctl $s is-active "$u" 2>/dev/null) ; $(systemctl $s show "$u" -p ActiveEnterTimestamp -p NRestarts -p LastTriggerUSec 2>/dev/null | tr '\n' ' ')"
    journalctl $s -u "$u" --since "-48h" --no-pager -n 6 -o short-iso 2>/dev/null | cut -c1-220 | masque | sed 's/^/      /'; done; done
  pgrep -af "$1" | grep -v -e pgrep -e lot2 | cut -c1-200 | sed 's/^/  processus : /'; }
appelants_de() { grep -rlI --exclude-dir={.git,node_modules,venv,.venv,__pycache__,bak} -e "$1" ~/empire-ia ~/.hermes ~/.config/systemd/user 2>/dev/null | grep -v "/etat/" | head -12 | sed 's/^/  cité dans : /'; }

# 0) connecteur : état, limite de fichiers ouverts, relance s'il est une unité utilisateur
connecteur() { local O="$E/lot2_connecteur.txt" P; : > "$O"
  P=$(ss -ltnpH 'sport = :8765' 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1); echo "processus sur 8765 : ${P:-aucun}" >> "$O"
  if [ -n "$P" ]; then ps -o pid,etime,rss,cmd -p "$P" | cut -c1-200 >> "$O"
    echo "fichiers ouverts : $(ls /proc/$P/fd 2>/dev/null | wc -l) ; limite : $(grep 'open files' /proc/$P/limits 2>/dev/null | awk '{print $4}')" >> "$O"
    U=$(systemctl --user status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); echo "unité utilisateur : ${U:-aucune}" >> "$O"
    journalctl --user -u "${U:-x}" --since "-2h" --no-pager -n 15 -o short-iso 2>/dev/null | cut -c1-240 | masque >> "$O"
    if [ -n "$U" ]; then systemctl --user restart "$U"; sleep 8; echo "relancé : $(systemctl --user is-active "$U") $(date -u +%T)" >> "$O"
    else echo "pas une unité utilisateur : pas relancé (sudo nécessaire, hors lot)" >> "$O"; fi; fi; }

# 1) RouteLLM (73, 220) : le fichier signal est-il encore écrit, et par qui ?
routellm() { local O="$E/lot2_routellm.txt"; : > "$O"
  echo "== fichiers ==" >> "$O"; quand "$E/routellm_signal.json" "$V/signal_routellm.py" >> "$O"; head -c 600 "$E/routellm_signal.json" | masque >> "$O"; echo >> "$O"
  echo "== qui l'appelle ==" >> "$O"; appelants_de signal_routellm >> "$O"; appelants_de routellm_signal >> "$O"
  echo "== unités et processus ==" >> "$O"; unite routellm >> "$O"
  echo "== paquet routellm installé ==" >> "$O"; find ~ -maxdepth 6 -type d -name 'routellm*' -path '*site-packages*' 2>/dev/null | head -3 >> "$O"; }

# 2) Cron « Perfection des skills » (77) : ce qu'il appelle vraiment et ce qu'il a fait
perfection() { local O="$E/lot2_perfection.txt"; : > "$O"
  python3 - ~/.hermes/cron/jobs.json >> "$O" 2>&1 <<'PY'
import json, sys, re
try: d = json.load(open(sys.argv[1]))
except Exception as e: print("jobs.json illisible :", e); sys.exit()
jobs = d.get("jobs", d) if isinstance(d, dict) else d
print("tâches cron Hermes :", len(jobs))
for j in jobs:
    t = json.dumps(j, ensure_ascii=False)
    if re.search(r"perfection|skill|codex", t, re.I):
        print("---"); [print(f"  {k} : {str(v)[:300]}") for k, v in j.items() if k not in ("prompt",)]
        print("  prompt (début) :", str(j.get("prompt", ""))[:400].replace("\n", " "))
PY
  echo "== codex sur le VPS ==" >> "$O"; command -v codex >> "$O" 2>&1 || echo "  commande codex absente" >> "$O"
  grep -rIl -i codex ~/.hermes/cron 2>/dev/null | head -5 | sed 's/^/  codex cité dans : /' >> "$O"
  crontab -l 2>/dev/null | grep -i -e perfection -e codex -e skill | sed 's/^/  crontab : /' >> "$O"; unite 'perfection|codex' >> "$O"
  echo "== 3 dernières sorties ==" >> "$O"
  ls -t ~/.hermes/cron/output/*/* 2>/dev/null | xargs -r grep -l -i -e perfection -e skill 2>/dev/null | head -3 | while read -r f; do
    echo "--- $f ($(date -d @"$(stat -c %Y "$f")" '+%F %T'))" >> "$O"; head -c 1200 "$f" | masque >> "$O"; echo >> "$O"; done; }

# 3) Signes de travail (137 coeur-veille, 143 strangler-executeur, 198 agent_crewai.py)
travail() { local O="$E/lot2_travail.txt"; : > "$O"
  for m in coeur-veille strangler agent_crewai; do echo "== $m ==" >> "$O"; unite "$m" >> "$O"; appelants_de "$m" >> "$O"; done
  echo "== fichiers produits ==" >> "$O"; quand "$E/coeur_veille.jsonl" "$E/coeur_veille.json" "$E/strangler_fiche.json" "$E/strangler_completer_fiche.json" "$V/agent_crewai.py" >> "$O"
  echo "-- 3 dernières lignes coeur_veille.jsonl --" >> "$O"; tail -3 "$E/coeur_veille.jsonl" 2>/dev/null | cut -c1-300 | masque >> "$O"
  echo "-- strangler_fiche.json --" >> "$O"; head -c 700 "$E/strangler_fiche.json" 2>/dev/null | masque >> "$O"; echo >> "$O"
  ls -la --time-style=+%F_%T "$E/agents_crewai" 2>/dev/null | head -8 >> "$O"; }

# 4) Hermes fait-il le même travail ? (144 cerveau_entite, 208 liaison_entites, 215 rag_skills, 63 CrewAI, 68 smolagents)
hermes() { local O="$E/lot2_hermes.txt" H=~/.local/bin/hermes; : > "$O"
  echo "== Hermes : version et fonctions ==" >> "$O"; $H --version >> "$O" 2>&1
  for c in "skills list" "cron list" "profile list" "tools list"; do echo "-- hermes $c --" >> "$O"; timeout 60 $H $c 2>&1 | head -25 | cut -c1-160 >> "$O"; done
  grep -nE "^(delegation|skills|memory|agent|curator)" -A4 ~/.hermes/config.yaml 2>/dev/null | masque | head -40 >> "$O"
  for m in cerveau_entite liaison_entites rag_skills crewai smolagents; do echo "== $m ==" >> "$O"
    f=$(ls -d "$V"/*$m* ~/empire-ia/*$m* 2>/dev/null | head -1); echo "  fichier : ${f:-introuvable}" >> "$O"
    [ -f "$f" ] && head -20 "$f" | grep -E '^\s*(#|"""|'"'''"')|^"""' | head -8 | cut -c1-200 | sed 's/^/    /' >> "$O"
    unite "$m" >> "$O"; appelants_de "$m" >> "$O"; done; }

# 5) Modules déjà installés qui feraient le même travail (31, 46, 60, 62, 65)
equivalents() { local O="$E/lot2_equivalents.txt"; : > "$O"
  for m in 'st2|stackstorm' 'ansible-rulebook|eda' 'aide' 'osquery' 'promptfoo' 'phoenix' 'langfuse' 'openhands'; do echo "== $m ==" >> "$O"; unite "$m" >> "$O"; done
  echo "== conteneurs ==" >> "$O"; docker ps --format '{{.Names}} | {{.Status}} | {{.Image}}' 2>/dev/null | grep -iE 'st2|stackstorm|phoenix|langfuse|openhands|promptfoo' >> "$O"
  echo "== versions ==" >> "$O"; for b in osqueryi aide promptfoo claude ansible-rulebook; do printf '  %s : ' "$b" >> "$O"; (command -v $b >/dev/null && timeout 20 $b --version 2>&1 | head -1) >> "$O" || echo absent >> "$O"; done
  echo "== aide : derniers passages ==" >> "$O"; ls -la --time-style=+%F_%T /var/log/aide 2>/dev/null | tail -4 >> "$O"
  echo "== Langfuse : santé et traces récentes ==" >> "$O"; curl -s -m 10 127.0.0.1:3000/api/public/health >> "$O" 2>&1; echo >> "$O"; }

# 6) Les 15 jamais installés : traces sur le VPS ? et ressources réelles du VPS
quinze() { local O="$E/lot2_quinze.txt"; : > "$O"
  echo "== VPS : cœurs, mémoire, charge ==" >> "$O"; nproc >> "$O"; free -m | head -2 >> "$O"; uptime >> "$O"
  for m in keep exo build-your-own-radar portkey agent-router tensorzero kong new-api claude-code-router higress Voyager ProactiveAgent instagram-account-mcp registry LatentMAS; do
    r=$(ls -d "$V"/*"$m"* ~/*"$m"* 2>/dev/null | head -2 | tr '\n' ' '); d=$(docker ps -a --format '{{.Names}}' 2>/dev/null | grep -i "$m" | head -2 | tr '\n' ' ')
    echo "  $m : dossier ${r:-aucun} ; conteneur ${d:-aucun} ; processus $(pgrep -fc "$m" 2>/dev/null)" >> "$O"; done; }

T=$(date +%s); connecteur; echo "connecteur : fini" >> "$RES"
for j in routellm perfection travail hermes equivalents quinze; do
  ( s=$(date +%s); $j; c=$?; echo "$j : $([ $c = 0 ] && echo fini || echo "ARRÊT code $c") en $(( $(date +%s) - s )) s" >> "$RES" ) & done
wait; echo "lot 2 fini $(date -u +%FT%TZ) en $(( $(date +%s) - T )) s ; rien n'a été arrêté ni retiré" >> "$RES"
