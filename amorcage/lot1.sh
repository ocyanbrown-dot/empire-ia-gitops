# Lot 1 : 9 chantiers en parallèle, une seule commande, aucune étape à suivre.
# Chaque chantier écrit etat/lot1_<nom>.txt ; le résumé est etat/resume_lot1.txt (Claude le lit par le connecteur).
# Un chantier qui dépend d'un autre l'attend et s'arrête avec la cause si l'autre a échoué. Rien qui demande sudo. Le mode appliquer de GitOps tourne sur ton oui de 23:12.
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

# 7) faits des 105 changements décidés (inventory/verdicts.yml) : unités, processus et fichiers qui existent encore (lecture seule)
faits_105() { local O="$E/lot1_faits_105.txt"
  systemctl --user list-unit-files --no-legend > /tmp/lot1_u.txt 2>/dev/null; ls /etc/systemd/system >> /tmp/lot1_u.txt 2>/dev/null
  ps -eo pid,etimes,args --no-headers > /tmp/lot1_p.txt
  timeout 600 python3 - "$R/inventory/verdicts.json" > "$O" 2>&1 <<'PY'
import sys, re, os, json
v = json.load(open(sys.argv[1]))["changements"]
units = open("/tmp/lot1_u.txt", errors="replace").read().split("\n"); procs = open("/tmp/lot1_p.txt", errors="replace").read().split("\n")
racines = [os.path.expanduser(x) for x in ("~/empire-ia", "~/.hermes/plugins", "~/.hermes/skills", "~/.local/bin", "~/duet")]
fichiers = []
for r in racines:
    for dp, dn, fn in os.walk(r):
        dn[:] = [d for d in dn if d not in ("_venvs", ".git", "node_modules", "mem0_data", "logs", "__pycache__", ".venv-librosa")]
        if dp.count(os.sep) - r.count(os.sep) > 3: dn[:] = []
        fichiers += [os.path.join(dp, f) for f in fn] + [os.path.join(dp, d) for d in dn]
def cles(m):
    k = set(re.findall(r"[\w.-]+\.(?:py|sh|timer|service|json|md|ps1)", m))
    k |= {w.lower() for w in re.findall(r"[A-Za-z][\w-]{3,}", m) if w.lower() not in ("plugin", "hermes", "minuteries", "registre", "module", "modules", "contrôle", "gratuit", "conteneur", "serveur")}
    return sorted(k)[:6]
print("ligne | action | module | clés | unités | processus | fichiers (3 premiers)")
for e in v:
    k = cles(e["module"]); kl = sorted({y for x in k for y in (x.lower().rsplit(".", 1)[0], x.lower().rsplit(".", 1)[0].replace("_", "-"))})
    u = [x.split()[0] for x in units if x.strip() and any(c in x.lower() for c in kl)][:4]
    p = [x.split(None, 2)[2][:70] for x in procs if x.strip() and len(x.split(None, 2)) == 3 and any(c in x.split(None, 2)[2].lower() for c in kl) and "lot1" not in x][:3]
    f = [x.replace(os.path.expanduser("~"), "~") for x in fichiers if any(c in os.path.basename(x).lower() for c in kl)][:3]
    print(f'{e["ligne"]} | {e["action"]} | {e["module"][:45]} | {",".join(k)[:60]} | {",".join(u) or "-"} | {" ; ".join(p) or "-"} | {" ; ".join(f) or "-"}')
PY
}

# 8) priorités de l'audit (lecture seule) : Mem0 qui tourne encore, repli Gemini de rythme_kanban, OSS Insight, ADR, agentgateway
priorites() { local O="$E/lot1_priorites.txt"
  { echo "== Mem0 (retiré 21:24) : tourne encore ? =="; ps -eo pid,etimes,args --no-headers | grep -iE "mem0|5818" | grep -v grep
    ss -ltnp 2>/dev/null | grep -E ":5818\b"; systemctl --user list-units --all --no-legend | grep -i mem0
    echo "-- qui l'appelle encore --"; grep -rnE "5818|mem0" ~/empire-ia/jev* ~/.hermes/plugins ~/empire-ia/vole/*.py 2>/dev/null | grep -vE "\.bak|avant" | cut -c1-200 | head -15
    echo "== rythme_kanban : repli Gemini ? =="; grep -rniE "gemini|fallback|repli" ~/empire-ia/vole/rythme_kanban 2>/dev/null | cut -c1-200 | head -15
    systemctl --user list-units --all --no-legend | grep -i kanban
    echo "== OSS Insight (fermé le 04/12/2026) : qui l'appelle ? =="; timeout 120 grep -rlI "ossinsight" ~/empire-ia ~/.hermes/skills --exclude-dir=_venvs --exclude-dir=.git 2>/dev/null | head
    echo "== ADR : nombre et outil =="; ls ~/empire-ia/docs/adr 2>/dev/null | wc -l; command -v adr; ls ~/empire-ia/docs/adr 2>/dev/null | tail -3
    echo "== agentgateway : fichiers de la dernière version (pour figer version et somme de contrôle) =="
    curl -s -m 30 https://api.github.com/repos/agentgateway/agentgateway/releases?per_page=3 | python3 -c 'import sys,json
for r in json.load(sys.stdin):
    print(r["tag_name"], r["published_at"]); [print("  ", a["name"], a["size"]) for a in r["assets"] if "linux" in a["name"].lower() or "sha" in a["name"].lower() or "check" in a["name"].lower()]'
  } > "$O" 2>&1; }

# 9) GitOps en mode appliquer (oui d'Ocyan 23:12) : contrôle à blanc d'abord, puis application, VPS + tour, sans les plays sudo.
#    S'arrête avec la cause si le contrôle à blanc échoue. Ne retire rien d'autre que ce que le dépôt décrit déjà (Mem0, tunnel tour-ollama).
gitops() { local O="$E/lot1_gitops.txt" L="$E/lot1_gitops_journal.txt" AP=~/.local/bin/ansible-pull
  local ARGS=(-U git@github-empire-gitops:ocyanbrown-dot/empire-ia-gitops.git -C main -d "$C" --accept-host-key -i inventory/hosts.yml --limit vps,tour --skip-tags root)
  : > "$L"; echo "== 1) contrôle à blanc (mode vérifier) ==" > "$O"
  nice -n 10 "$AP" "${ARGS[@]}" --check --diff -e gitops_mode=verifier site.yml >> "$L" 2>&1; local c=$?
  sed -n '/PLAY RECAP/,$p' "$L" >> "$O"; echo "code $c" >> "$O"
  if [ $c -ne 0 ]; then echo "ARRÊT : le contrôle à blanc échoue, rien n'est appliqué. Cause :" >> "$O"; grep -E "fatal:|FAILED|UNREACHABLE|ERROR" "$L" | cut -c1-300 | head -8 >> "$O"; return 1; fi
  echo "== 2) application (mode appliquer) ==" >> "$O"; echo "===== application =====" >> "$L"
  nice -n 10 "$AP" "${ARGS[@]}" site.yml >> "$L" 2>&1; c=$?
  sed -n '/===== application/,$p' "$L" | sed -n '/PLAY RECAP/,$p' >> "$O"; echo "code $c" >> "$O"
  sed -n '/===== application/,$p' "$L" | grep -E "^changed:" | cut -c1-200 >> "$O"
  [ $c -ne 0 ] && { echo "ÉCHEC pendant l'application. Cause :" >> "$O"; sed -n '/===== application/,$p' "$L" | grep -E "fatal:|FAILED|UNREACHABLE|ERROR" | cut -c1-300 | head -8 >> "$O"; return 1; }
  echo "== 3) preuve : la minuterie tourne en mode appliquer ==" >> "$O"
  systemctl --user cat empire-gitops.service | grep -E "^(Description|ExecStart)" | cut -c1-250 >> "$O"
  systemctl --user list-timers empire-gitops.timer --no-legend >> "$O"
  grep -q -- "--check" <(systemctl --user cat empire-gitops.service | grep ^ExecStart) && { echo "ÉCHEC : l'unité contient encore --check" >> "$O"; return 1; }
  echo "mode appliquer EN SERVICE (prochain passage sur la minuterie ci-dessus)" >> "$O"; }

T=$(date +%s)
for j in hermes_nom inventaire options_litellm options_hermes appelants prefect_etat faits_105 priorites gitops; do
  ( s=$(date +%s); $j; c=$?; echo "$j : $([ $c = 0 ] && echo fini || echo "ARRÊT code $c") en $(( $(date +%s) - s )) s" >> "$RES" ) & done
wait
cp "$R/docs/REGISTRE_MODULES.md" "$E/registre_modules.md"
{ echo "lot 1 fini $(date -u +%FT%TZ) en $(( $(date +%s) - T )) s"
  echo "-- hors lot, attend ton oui ou sudo --"
  echo "  appelant « litellm » dans la liste de la porte (fichier root, sudo, change la règle de la porte)"
  echo "  plays sudo du GitOps (tag root : etckeeper, Nomad, ollama.service de la tour) : une ligne à part avec ton mot de passe"
  echo "  les 56 retraits de l'audit ; retrait du conteneur honcho-ollama ; retrait des plugins qqbot et weixin de Hermes"; } >> "$RES"
rm -rf -- "${R:?}"
