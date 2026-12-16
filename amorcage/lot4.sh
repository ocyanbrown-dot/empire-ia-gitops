# Lot 4 (16/12, Ocyan 00:04 « on fait tout ce soir ») : une commande, chantiers en parallèle.
#  A. connecteur de lecture : cause de la panne (lot 3, lecture seule)
#  B. agentgateway remplace LiteLLM : essai à blanc sur le port 15798, puis bascule seulement si chaque nom de modèle
#     qui marche sur LiteLLM marche aussi sur agentgateway ; retour automatique à LiteLLM si la vérification après bascule échoue.
#     LiteLLM n'est pas désinstallé (fichiers et config gardés) : retour = amorcage/retour_litellm.sh. Redis (103) s'arrête avec.
#  C. Hermes fait-il travailler plusieurs agents ensemble ? (preuve pour CrewAI et smolagents)
#  D. promptfoo et Phoenix partent (Ocyan 00:04) : arrêtés et désactivés, données gardées.
# Résultats : etat/lot4_*.txt ; résumé à l'écran (le connecteur ne lit plus les fichiers).
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E"
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
echo "lot 4 lancé $(date -u +%FT%TZ)" > "$E/resume_lot4.txt"

# ---------- A ----------
connecteur() { bash <(git -C "$G" show origin/main:amorcage/lot3.sh) > "$E/lot4_connecteur_ecran.txt" 2>&1; }

# ---------- C ----------
hermes_multi() { local O="$E/lot4_hermes.txt" H=~/.local/bin/hermes; : > "$O"
  echo "== outils de Hermes qui lancent d'autres agents ==" >> "$O"; timeout 90 $H tools list 2>&1 | grep -iE 'delegat|subagent|agent' | head -10 >> "$O"
  echo "== config delegation ==" >> "$O"; grep -nE '^(delegation|agents?|subagents?):' -A8 ~/.hermes/config.yaml 2>/dev/null | masque | head -20 >> "$O"
  echo "== version ==" >> "$O"; $H --version >> "$O" 2>&1; }

# ---------- D ----------
retirer() { local O="$E/lot4_retraits.txt"; : > "$O"
  for m in promptfoo phoenix; do echo "== $m ==" >> "$O"
    systemctl --user list-unit-files --no-legend 2>/dev/null | awk '{print $1}' | grep -i "$m" | while read -r u; do
      systemctl --user disable --now "$u" >> "$O" 2>&1; echo "  [user] $u : $(systemctl --user is-active "$u")" >> "$O"; done
    systemctl list-unit-files --no-legend 2>/dev/null | awk '{print $1}' | grep -i "$m" | sed 's/^/  [système, sudo nécessaire, pas touché] /' >> "$O"
    docker ps -a --format '{{.Names}}' 2>/dev/null | grep -i "$m" | while read -r c; do
      docker update --restart=no "$c" >/dev/null 2>&1; docker stop "$c" >/dev/null 2>&1; echo "  [conteneur] $c : $(docker inspect -f '{{.State.Status}}' "$c")" >> "$O"; done
    pgrep -af "$m" | grep -v -e pgrep -e lot4 | cut -c1-160 | sed 's/^/  encore en marche : /' >> "$O"; done
  echo "== qui les appelait (à corriger) ==" >> "$O"; grep -rlI --exclude-dir={.git,node_modules,venv,.venv,__pycache__,bak} -iE 'phoenix|promptfoo' ~/empire-ia/vole ~/.config/systemd/user 2>/dev/null | head -10 | sed 's/^/  /' >> "$O"; }

# ---------- B ----------
passerelle() { local O="$E/lot4_agentgateway.txt" V=v1.8.1 SUM=69ed119d794b772eaeab84e7384043a8557c3b336c7a1988284ad682549bb191
  local B=~/.local/bin/agentgateway C=~/.config/agentgateway; mkdir -p "$C" ~/.local/share/agentgateway; chmod 700 "$C"; : > "$O"
  # 1) binaire officiel, somme vérifiée
  if ! echo "$SUM  $B" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL -m 120 -o "$B.tmp" "https://github.com/agentgateway/agentgateway/releases/download/$V/agentgateway-linux-amd64" && echo "$SUM  $B.tmp" | sha256sum -c --status && mv "$B.tmp" "$B" && chmod +x "$B" \
      || { echo "ÉCHEC : binaire non téléchargé ou somme fausse" >> "$O"; return; }; fi
  echo "binaire : $($B -V 2>&1)" >> "$O"
  # 2) LiteLLM : processus, config, unité
  local P CFG U PORTEE
  P=$(ss -ltnpH 'sport = :5798' | grep -oP 'pid=\K[0-9]+' | head -1); [ -z "$P" ] && { echo "ÉCHEC : rien n'écoute sur 5798" >> "$O"; return; }
  CFG=$(tr '\0' '\n' < /proc/$P/cmdline | grep -A1 -E '^--config$|^-c$' | tail -1); [ -f "$CFG" ] || CFG=$(readlink -f "/proc/$P/cwd")/$CFG
  U=$(systemctl --user status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); PORTEE=user
  [ -z "$U" ] && { U=$(systemctl status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); PORTEE=système; }
  echo "LiteLLM : pid $P, config $CFG, unité ${U:-aucune} ($PORTEE), mémoire $(ps -o rss= -p "$P" | awk '{printf "%d Mo", $1/1024}')" >> "$O"
  [ -f "$CFG" ] || { echo "ÉCHEC : config LiteLLM introuvable" >> "$O"; return; }
  # 3) traduction officielle (agentgateway import --from litellm) + réglages : 127.0.0.1 seulement, pas d'IPv6, aucun repli
  $B import --from litellm -f "$CFG" -o "$C/import.yaml" > "$C/import_rapport.txt" 2>&1; echo "== rapport d'import ==" >> "$O"; cut -c1-220 "$C/import_rapport.txt" | masque >> "$O"
  tr '\0' '\n' < /proc/$P/environ | grep -E "^($(grep -oE 'os\.environ/[A-Za-z0-9_]+' "$CFG" | cut -d/ -f2 | sort -u | paste -sd'|')|LANGFUSE_[A-Z_]+|LITELLM_MASTER_KEY)=" > "$C/env"; chmod 600 "$C/env"
  python3 - "$C" <<'PY'
import yaml, sys, os, base64
c = sys.argv[1]; d = yaml.safe_load(open(f"{c}/import.yaml"))
env = dict(l.rstrip("\n").split("=", 1) for l in open(f"{c}/env") if "=" in l)
cf = d.setdefault("config", {})
cf.update({"enableIpv6": False, "adminAddr": "127.0.0.1:15000", "readinessAddr": "127.0.0.1:15021", "statsAddr": "127.0.0.1:15020",
           "database": {"url": "sqlite://" + os.path.expanduser("~/.local/share/agentgateway/data.db")}})
pk, sk = env.get("LANGFUSE_PUBLIC_KEY"), env.get("LANGFUSE_SECRET_KEY")
if pk and sk:   # traces vers Langfuse (Langfuse reste, Ocyan 00:04), par OpenTelemetry
    hote = env.get("LANGFUSE_HOST", "http://127.0.0.1:3000").rstrip("/")
    cf["tracing"] = {"otlpEndpoint": hote + "/api/public/otel", "otlpProtocol": "http",
                     "headers": {"Authorization": "'Basic " + base64.b64encode(f"{pk}:{sk}".encode()).decode() + "'"}}
d.pop("ui", None)
for port, nom in ((15798, "essai"), (5798, "prod")):
    d["gateways"] = {"default": {"port": port, "bindAddress": "127.0.0.1"}}
    yaml.safe_dump(d, open(f"{c}/config_{nom}.yaml", "w"), sort_keys=False)
print("modèles :", " ".join(m["name"] for m in d.get("llm", {}).get("models", [])))
PY
  chmod 600 "$C"/config_*.yaml; python3 -c "import yaml,sys;print(' '.join(m['name'] for m in yaml.safe_load(open(sys.argv[1]))['llm']['models']))" "$C/config_essai.yaml" > "$C/noms" 2>>"$O"
  ( set -a; . "$C/env"; set +a; $B -f "$C/config_essai.yaml" --validate-only ) >> "$O" 2>&1 || { echo "ÉCHEC : config refusée" >> "$O"; return; }
  # 4) chemins appelés sur LiteLLM ces dernières 24 h (une route hors chat/completions bloque la bascule)
  local AUTRES; AUTRES=$( { journalctl --user -u "${U:-x}" --since -24h --no-pager 2>/dev/null; journalctl -u "${U:-x}" --since -24h --no-pager 2>/dev/null; } \
    | grep -oE '"(POST|GET) /[^ "?]*' | sort | uniq -c | sort -rn | grep -vE '/(v1/)?(chat/completions|models|health[a-z/]*)$')
  echo "== autres routes appelées sur LiteLLM (24 h) ==" >> "$O"; echo "${AUTRES:-aucune}" >> "$O"
  # 5) essai à blanc : chaque nom sur LiteLLM puis sur agentgateway (5 jetons max par appel)
  systemd-run --user --unit=agentgateway-essai --collect -p EnvironmentFile="$C/env" "$B" -f "$C/config_essai.yaml" >/dev/null 2>&1; sleep 6
  local CLE; CLE=$(grep -E '^LITELLM_MASTER_KEY=' "$C/env" | cut -d= -f2-); local OKL=0 OKA=0 MANQUE=""
  echo "== essai : nom | LiteLLM | agentgateway ==" >> "$O"
  for n in $(cat "$C/noms"); do
    q='{"model":"'"$n"'","messages":[{"role":"user","content":"Réponds seulement : ok"}],"max_tokens":5}'
    l=$(curl -s -o /dev/null -w '%{http_code}' -m 90 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' ${CLE:+-H "Authorization: Bearer $CLE"} -d "$q")
    a=$(curl -s -o "$C/rep_$n.txt" -w '%{http_code} %{time_total}s' -m 90 127.0.0.1:15798/v1/chat/completions -H 'content-type: application/json' -d "$q")
    echo "  $n | $l | $a" >> "$O"; [ "$l" = 200 ] && OKL=$((OKL+1)); [ "$l" = 200 ] && [ "${a%% *}" != 200 ] && MANQUE="$MANQUE $n"; [ "${a%% *}" = 200 ] && OKA=$((OKA+1)); done
  echo "agentgateway en essai : $(ps -o rss= -C agentgateway | awk '{s+=$1} END {printf "%d Mo", s/1024}')" >> "$O"
  systemctl --user stop agentgateway-essai 2>/dev/null
  # 6) bascule : seulement si rien ne manque, aucune autre route, LiteLLM en unité utilisateur
  if [ -n "$MANQUE" ] || [ -n "$AUTRES" ] || [ "$PORTEE" != user ] || [ "$OKL" = 0 ]; then
    echo "PAS DE BASCULE : manque [${MANQUE# }] ; autres routes [$( [ -n "$AUTRES" ] && echo oui || echo non)] ; LiteLLM $PORTEE ; OK LiteLLM $OKL" >> "$O"; return; fi
  echo "$U" > "$C/litellm_unite"
  cat > ~/.config/systemd/user/agentgateway.service <<UNIT
[Unit]
Description=agentgateway (agentgateway/agentgateway $V) : passerelle LLM sur 127.0.0.1:5798, remplace LiteLLM (Ocyan 16/12 00:04)
[Service]
EnvironmentFile=$C/env
ExecStart=$B -f $C/config_prod.yaml
Restart=always
RestartSec=3
[Install]
WantedBy=default.target
UNIT
  systemctl --user daemon-reload; systemctl --user disable --now "$U" >> "$O" 2>&1; sleep 2
  systemctl --user enable --now agentgateway.service >> "$O" 2>&1; sleep 6
  local KO=""; for n in $(cat "$C/noms"); do [ "$(curl -s -o /dev/null -w '%{http_code}' -m 90 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' -d '{"model":"'"$n"'","messages":[{"role":"user","content":"ok"}],"max_tokens":3}')" = 200 ] || { grep -q "  $n | 200 " "$O" && KO="$KO $n"; }; done
  local PORTE; PORTE=$(curl -s -o /dev/null -w '%{http_code}' -m 90 127.0.0.1:5799/v1/chat/completions -H 'content-type: application/json' -H 'X-Porte-Appelant: tos_production' -d '{"model":"'"$(head -c 200 "$C/noms" | awk '{print $1}')"'","messages":[{"role":"user","content":"ok"}],"max_tokens":3}')
  echo "après bascule : noms en échec [${KO# }] ; par la porte 5799 : $PORTE" >> "$O"
  if [ -n "$KO" ]; then echo "RETOUR AUTOMATIQUE à LiteLLM" >> "$O"; bash <(git -C "$G" show origin/main:amorcage/retour_litellm.sh) >> "$O" 2>&1; return; fi
  echo "BASCULE FAITE $(date -u +%T) : agentgateway sur 5798, LiteLLM arrêté et désactivé (fichiers gardés)" >> "$O"
  for c in $(docker ps --format '{{.Names}}' 2>/dev/null | grep -iE 'redis-cache'); do docker update --restart=no "$c" >/dev/null; docker stop "$c" >/dev/null; echo "Redis $c arrêté (données gardées)" >> "$O"; done
  echo "mémoire : agentgateway $(ps -o rss= -C agentgateway | awk '{s+=$1} END {printf "%d Mo", s/1024}')" >> "$O"; }

connecteur & hermes_multi & retirer & passerelle & wait
for f in agentgateway hermes retraits; do echo "== $f ==" >> "$E/resume_lot4.txt"; cat "$E/lot4_$f.txt" >> "$E/resume_lot4.txt"; done
echo "lot 4 fini $(date -u +%FT%TZ)" >> "$E/resume_lot4.txt"
clear 2>/dev/null; echo "===== LOT 4 (copie tout ce qui est entre les deux barres) ====="
cat "$E/lot4_connecteur_ecran.txt" | sed -n '/=====/,/=====/p' | grep -v '^=====' | cut -c1-200
grep -E '^(binaire|LiteLLM|ÉCHEC|PAS DE BASCULE|BASCULE|RETOUR|après bascule|Redis|mémoire|agentgateway en essai)|^  [a-z0-9_.-]+ \| ' "$E/lot4_agentgateway.txt" | cut -c1-200
grep -iE 'delegat|subagent' "$E/lot4_hermes.txt" | head -4 | cut -c1-160
grep -E '^\s+\[' "$E/lot4_retraits.txt" | head -8 | cut -c1-160
echo "====="
