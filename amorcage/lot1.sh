# Lot 1 : plusieurs chantiers en parallèle, une seule commande, aucune étape à suivre.
# Chaque chantier écrit etat/lot1_<nom>.txt ; le résumé est etat/resume_lot1.txt (Claude le lit par le connecteur).
# Un chantier qui dépend d'un autre l'attend et s'arrête avec la cause si l'autre a échoué. Rien qui demande sudo ou ton oui.
E=~/empire-ia/etat; C=~/.cache/empire-ia-gitops; mkdir -p "$E/inventaire"; RES="$E/resume_lot1.txt"
git -C "$C" fetch -q origin main; R=$(mktemp -d); git -C "$C" archive origin/main | tar -x -C "$R"
PORTE=~/empire-ia/porte/logs/porte.jsonl; D7="$E/diag_etape7d.txt"
echo "lot 1 lancé $(date -u +%FT%TZ)" > "$RES"
appel() {  # appel <nom d'appelant ou vide> -> "HTTP code | modèle ou erreur"
  local B; B=$(curl -s -m 90 -w '\n%{http_code}' 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' ${1:+-H "X-Porte-Appelant: $1"} \
    -d '{"model":"glm-5-3-flash-uncensored","max_tokens":20,"messages":[{"role":"user","content":"Réponds seulement : OK"}]}')
  echo "HTTP $(echo "$B" | tail -1) | $(echo "$B" | head -n -1 | python3 -c 'import sys,json
t=sys.stdin.read()
try: d=json.loads(t); print("modèle", d["model"], "réponse", (d["choices"][0]["message"]["content"] or "").strip()[:30])
except Exception: print("erreur", t.replace("\n"," ")[:160])')"; }
porte_depuis() { python3 - "$1" "$PORTE" <<'PY'
import json, sys, datetime, collections
t0 = datetime.datetime.fromtimestamp(int(sys.argv[1])).isoformat(timespec="seconds"); c = collections.Counter()
for l in open(sys.argv[2], encoding="utf-8", errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if str(d.get("ts", "")) >= t0 and d.get("fournisseur") == "ghost": c[(d.get("appelant"), d.get("code"))] += 1
print("  porte :", "; ".join(f"{a} {k} ×{v}" for (a, k), v in c.most_common()) or "aucun appel ghost")
PY
}

# 1) hermes_nom : attend la fin de la 7d ; si l'en-tête traverse LiteLLM (tos_production = 200), Hermes se nomme bascule_quota
hermes_nom() { local O="$E/lot1_hermes_nom.txt"; : > "$O"
  for i in $(seq 1 90); do grep -q '^fin :' "$D7" 2>/dev/null && break; sleep 10; done
  grep -q '^fin :' "$D7" || { echo "ARRÊT : la 7d n'a pas fini en 15 min" >> "$O"; return 1; }
  grep -q 'appelant tos_production : HTTP 200' "$D7" || { echo "ARRÊT : la 7d ne prouve pas que LiteLLM transmet le nom (voir diag_etape7d.txt)" >> "$O"; return 1; }
  echo "preuve avant : bascule_quota -> $(appel bascule_quota)" >> "$O"
  cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak-20261215-lot1
  python3 "$R/amorcage/hermes_nom_appelant.py" ~/.hermes/config.yaml >> "$O" 2>&1
  T0=$(date +%s); sleep 120; echo "-- 2 min après, sans relance de Hermes --" >> "$O"; porte_depuis "$T0" >> "$O"
  if ! python3 - "$T0" "$PORTE" <<'PY'
import json, sys, datetime
t0 = datetime.datetime.fromtimestamp(int(sys.argv[1])).isoformat(timespec="seconds")
ok = False
for l in open(sys.argv[2], errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if str(d.get("ts", "")) >= t0 and d.get("appelant") == "bascule_quota": ok = True
sys.exit(0 if ok else 1)
PY
  then U=$(systemctl --user list-units --type=service --all --no-legend --plain | awk 'tolower($1) ~ /^hermes.*gateway/ {print $1; exit}')
    if [ -n "$U" ]; then echo "Hermes n'a pas encore relu sa config : relance de $U" >> "$O"; systemctl --user restart "$U"; T0=$(date +%s); sleep 150
      echo "-- 2 min 30 après la relance --" >> "$O"; porte_depuis "$T0" >> "$O"
    else echo "aucun appel de Hermes en 2 min et aucune unité utilisateur hermes*gateway trouvée : rien relancé" >> "$O"; fi; fi
  echo "état $U : $(systemctl --user is-active "${U:-hermes-gateway.service}" 2>&1)" >> "$O"; }

# 2) inventaire découpé en petits fichiers lisibles (le gros fichier ne passe pas par le connecteur)
inventaire() { local I="$E/inventaire_brut.txt" O="$E/lot1_inventaire.txt"
  [ -s "$I" ] || { echo "ARRÊT : inventaire_brut.txt absent" > "$O"; return 1; }
  for t in $(grep -v '^#' "$I" | cut -d'|' -f1 | sort -u); do grep "^$t|" "$I" | sed 's/[^[:print:]]//g' > "$E/inventaire/$t.txt"; done
  { echo "fichiers :"; wc -l "$E"/inventaire/*.txt; } > "$O"; }

# 3) options éteintes de LiteLLM : le schéma officiel (modèles pydantic de LiteLLM) contre notre config
options_litellm() { local O="$E/lot1_options_litellm.txt"
  P=$(systemctl --user show litellm-glm.service -p MainPID --value); PY=$(readlink -f /proc/$P/exe 2>/dev/null)
  case "$PY" in *python*) ;; *) PY=$(tr '\0' ' ' < /proc/$P/cmdline 2>/dev/null | awk '{print $1}'); head -1 "$PY" 2>/dev/null | grep -q python && PY=$(head -1 "$PY" | sed 's/^#!//');; esac
  "$PY" - ~/empire-ia/litellm-glm/config.yaml > "$O" 2>&1 <<'PY'
import sys, yaml, inspect
cfg = yaml.safe_load(open(sys.argv[1]))
def sec(nom, champs, nos):
    print(f"== {nom} : {len(champs)} options officielles, {len(nos)} réglées par nous ==")
    for k, defaut in champs:
        if k in nos: etat = f"RÉGLÉE = {nos[k]!r}"[:90] if not any(x in k for x in ("key", "secret", "token", "password", "url")) else "RÉGLÉE (masquée)"
        elif defaut in (False, None, 0, [], {}): etat = f"ÉTEINTE par défaut ({defaut!r})"
        else: etat = f"défaut {defaut!r}"[:90]
        print(f"  {k} : {etat}")
    for k in nos:
        if k not in dict(champs): print(f"  {k} : RÉGLÉE mais inconnue du schéma (faute de frappe ou option retirée ?)")
try:
    from litellm.proxy._types import ConfigGeneralSettings
    f = ConfigGeneralSettings.model_fields
    sec("general_settings", [(k, v.default) for k, v in f.items()], cfg.get("general_settings") or {})
except Exception as e: print("general_settings : schéma illisible :", e)
try:
    from litellm import Router
    s = inspect.signature(Router.__init__).parameters
    sec("router_settings", [(k, p.default) for k, p in s.items() if k not in ("self", "model_list", "kwargs")], cfg.get("router_settings") or {})
except Exception as e: print("router_settings : schéma illisible :", e)
import litellm
print("version litellm :", getattr(litellm, "__version__", None) or __import__("importlib.metadata").metadata.version("litellm"))
PY
  echo "interpréteur : $PY" >> "$O"; }

# 4) options éteintes de Hermes : plugins sur disque ni allumés ni éteints avec raison, options à false/off dans sa config
options_hermes() { local O="$E/lot1_options_hermes.txt"
  python3 - ~/.hermes/config.yaml ~/.hermes/plugins > "$O" 2>&1 <<'PY'
import sys, os, yaml
c = yaml.safe_load(open(sys.argv[1])); p = c.get("plugins") or {}
on, off = set(p.get("enabled") or []), set(p.get("disabled") or [])
disque = sorted(os.listdir(sys.argv[2])) if os.path.isdir(sys.argv[2]) else []
print("== plugins ==")
for n in sorted(set(disque) | on | off):
    print(f"  {n} : {'allumé' if n in on else 'éteint (liste disabled)' if n in off else 'sur disque, NI allumé NI éteint'}{'' if n in disque else ' (pas sur disque)'}")
print("== options à false, off ou 0 dans config.yaml (chacune doit avoir une raison écrite) ==")
def tour(d, ch=""):
    if isinstance(d, dict):
        for k, v in d.items():
            if any(x in str(k).lower() for x in ("key", "token", "secret", "password")): continue
            tour(v, f"{ch}.{k}" if ch else str(k))
    elif d is False or d == "off" or (isinstance(d, int) and not isinstance(d, bool) and d == 0): print(f"  {ch} = {d!r}")
tour(c)
print("== serveurs MCP éteints ==")
for k, v in (c.get("mcp_servers") or {}).items():
    if not v.get("enabled", True): print("  ", k)
PY
}

# 5) qui appelle GLM (5798 ou 5799) et se nomme-t-il à la porte ?
appelants() { local O="$E/lot1_appelants.txt"
  { echo "fichier | se nomme (X-Porte-Appelant) ?"
    timeout 300 grep -rlE '127\.0\.0\.1:(5798|5799)|localhost:(5798|5799)' ~/empire-ia ~/.hermes/plugins ~/.hermes/skills ~/.local/bin \
      --include=*.py --include=*.sh --include=*.js --include=*.ts --include=*.yaml --include=*.json \
      --exclude-dir=_venvs --exclude-dir=.venv-librosa --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=mem0_data --exclude-dir=logs 2>/dev/null \
      | grep -vE '\.bak|avant|\.orig' | while read -r f; do n=$(grep -ohE "X-Porte-Appelant['\": ]+[a-z_]+" "$f" | head -1 | grep -oE '[a-z_]+$'); echo "$f | ${n:-NON}"; done
    echo "-- porte, 24 dernières heures : appelant | code | nombre --"; porte_depuis $(( $(date +%s) - 86400 )); } > "$O" 2>&1; }

# 6) Prefect : réserves de travail et exécutions en retard (lecture seule)
prefect_etat() { local O="$E/lot1_prefect.txt" B
  for B in ~/empire-ia/vole/_venvs/prefect/bin/prefect "$(command -v prefect)"; do [ -x "$B" ] && break; done
  { echo "binaire : $B"; timeout 60 "$B" version 2>&1 | head -3; timeout 60 "$B" work-pool ls 2>&1 | head -20
    echo "-- exécutions en retard (Late) --"; timeout 90 "$B" flow-run ls --state Late --limit 15 2>&1 | head -25; } > "$O" 2>&1; }

T=$(date +%s)
for j in hermes_nom inventaire options_litellm options_hermes appelants prefect_etat; do
  ( s=$(date +%s); $j; c=$?; echo "$j : $([ $c = 0 ] && echo fini || echo "ARRÊT code $c") en $(( $(date +%s) - s )) s" >> "$RES" ) & done
wait
cp "$R/docs/REGISTRE_MODULES.md" "$E/registre_modules.md"
{ echo "lot 1 fini $(date -u +%FT%TZ) en $(( $(date +%s) - T )) s"
  echo "-- hors lot, attend ton oui ou sudo --"
  echo "  appelant « litellm » dans la liste de la porte (fichier root, sudo, change la règle de la porte)"
  echo "  mode appliquer de GitOps ; retrait du conteneur honcho-ollama ; retrait des plugins qqbot et weixin de Hermes"; } >> "$RES"
rm -rf -- "${R:?}"
