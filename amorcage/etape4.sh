# Étape 4 (lecture et Git seulement, aucun service démarré ni arrêté) :
#  a) cron/jobs.json de Hermes : Git garde la définition des tâches, pas leur état d'exécution
#     (filtre "clean" de Git, mécanisme officiel gitattributes, avec jq de jqlang/jq)
#  b) inventaire des modules depuis l'état réel, c) audit des noms et modules officiels copié dans etat/
E=~/empire-ia/etat; S="$E/diag_etape4.txt"; : > "$S"; C=~/.cache/empire-ia-gitops
# a) jq officiel 1.8.1 (binaire publié par jqlang/jq, empreinte vérifiée), au même endroit que le rôle hermes_config
JQ=$HOME/.local/bin/jq
if [ ! -x "$JQ" ]; then
  mkdir -p ~/.local/bin && cd ~/.local/bin && curl -fsSL -O https://github.com/jqlang/jq/releases/download/jq-1.8.1/jq-linux-amd64 \
  && curl -fsSL https://github.com/jqlang/jq/releases/download/jq-1.8.1/sha256sum.txt | grep ' jq-linux-amd64$' | sha256sum -c - >> "$S" \
  && mv jq-linux-amd64 jq && chmod 755 jq
fi
echo "jq : $JQ $($JQ --version)" >> "$S"
cd ~/.hermes || exit 1
grep -qx '!/.gitattributes' .gitignore || printf '!/.gitattributes\n' >> .gitignore
grep -qx 'cron/jobs.json filter=etat-hermes' .gitattributes 2>/dev/null || printf 'cron/jobs.json filter=etat-hermes\n' >> .gitattributes
FILTRE='.jobs |= map(with_entries(select(.key | (startswith("last_") or IN("state","monitor_state","next_run_at","failure_streak","fire_claim")) | not)) | if (.repeat | type) == "object" then del(.repeat.completed) else . end)'
git config filter.etat-hermes.clean "$JQ --indent 2 '$FILTRE'"
git add -f .gitignore .gitattributes && git add --renormalize cron/jobs.json
git -c user.name="Hermes" -c user.email="hermes@empire.local" commit -q -m "Hermes : cron/jobs.json suivi sans son état d'exécution

Pourquoi : jobs.json mélange la définition des tâches (horaire, prompt, script, modèle) et leur état
(last_run_at, next_run_at, compteurs). Le filtre clean de Git retire l'état avant la comparaison :
seul un vrai changement de tâche apparaît comme dérive." </dev/null && echo ".hermes : COMMITÉ $(git rev-parse --short HEAD)" >> "$S"
echo ".hermes : dérive $(git status --porcelain | wc -l)" >> "$S"; git status --porcelain >> "$S"
# b) inventaire des modules
git -C "$C" show origin/main:amorcage/inventaire_modules.sh > "$E/inventaire_modules.sh" && bash "$E/inventaire_modules.sh" >> "$S" 2>&1
# c) audit des noms et modules officiels
git -C "$C" show origin/main:docs/AUDIT_MODULES.md > "$E/audit_modules.md" && echo "audit : $(wc -l < "$E/audit_modules.md") lignes dans etat/audit_modules.md" >> "$S"
# d) Mem0 (port 5818) : lecture seule, pour préparer le transfert des souvenirs vers Honcho (étape 5)
qui_ecoute() { ss -ltnpH "sport = :$1" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
{ echo "== Mem0 (5818) =="
  P=$(qui_ecoute 5818)
  if [ -n "$P" ]; then
    ps -o pid=,user=,unit=,uunit= -p "$P"
    echo "cmd : $(tr '\0' ' ' < /proc/$P/cmdline | cut -c1-300)"; echo "dossier : $(readlink /proc/$P/cwd)"
    U=$(ps -o uunit= -p "$P" | tr -d ' '); [ -n "$U" ] && [ "$U" != "-" ] && systemctl --user cat "$U" 2>/dev/null | grep -vi -E 'key|token|secret|password'
    PY=$(tr '\0' '\n' < /proc/$P/cmdline | grep -m1 -E 'python')
    [ -n "$PY" ] && (cd "$(readlink /proc/$P/cwd)" && "$PY" -c 'import importlib.metadata as m
for d in ("mem0ai","qdrant-client","chromadb","honcho-ai"):
    try: print(d, m.version(d))
    except Exception: print(d, "absent")')
    SRC=$(tr '\0' '\n' < /proc/$P/cmdline | grep -m1 -E '\.py$|:app|:application')
    echo "source : $SRC"
    F=$(readlink /proc/$P/cwd)/${SRC%%:*}; [ -f "$F" ] || F=$(readlink /proc/$P/cwd)/$(echo "${SRC%%:*}" | tr . /).py
    [ -f "$F" ] && grep -nE 'Memory|from_config|vector_store|collection|user_id|agent_id|run_id|qdrant|chroma|pgvector|provider|embedder|@app|route|def ' "$F" | grep -viE 'key|token|secret|password' | head -60
  else echo "rien n'écoute sur 5818"; fi
  echo "== Qui appelle Mem0 =="
  grep -rlE '5818|mem0' ~/.hermes/config.yaml ~/.hermes/skills ~/.hermes/cron/jobs.json ~/empire-ia/scripts ~/empire-ia/vole ~/empire-ia/config ~/empire-ia/socle ~/empire-ia/services ~/.config/systemd/user 2>/dev/null | head -40
  echo "== Honcho (10.77.0.5:8000) =="
  curl -s -m 10 http://10.77.0.5:8000/openapi.json | "$JQ" -r '"version : " + .info.version' 2>&1
  "$JQ" 'del(.. | .apiKey?, .api_key?, .key?, .token?)' ~/.hermes/honcho.json 2>&1 | head -30
  for py in ~/.local/share/uv/tools/*/bin/python /usr/bin/python3; do [ -x "$py" ] && echo "$py : honcho-ai $("$py" -c 'import importlib.metadata as m;print(m.version("honcho-ai"))' 2>/dev/null || echo absent)"; done
  echo "== Maillage (lecture) =="
  headscale version 2>&1 | head -2; dpkg -l headscale 2>/dev/null | tail -1 | cut -c1-80
  systemctl status headscale --no-pager 2>/dev/null | head -3
  ls -l /etc/headscale/ 2>&1 | head; grep -vE 'key|secret|token|private' /etc/headscale/config.yaml 2>/dev/null | grep -E '^(server_url|listen_addr|metrics_listen_addr|grpc_listen_addr|prefixes|  v4|base_domain|  base_domain|database|  type|derp)' | head -20
  tailscale status 2>&1 | head -10
  echo "== NATS =="; ps -eo pid,user,unit,args | grep -E '[n]ats-server' | cut -c1-160
  echo "== LLM local (11434) sur le VPS =="
  P=$(qui_ecoute 11434); [ -n "$P" ] && ps -o pid=,user=,unit=,uunit=,args= -p "$P" | cut -c1-200 || echo "rien n'écoute sur 11434"
} >> "$S" 2>&1
cat "$S"
