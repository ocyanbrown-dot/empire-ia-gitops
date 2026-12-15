# Étape 7c : prouver que LiteLLM répond par GLM. À l'étape 7b, la porte a refusé les 4 appels (403) parce que l'appel de test
# ne disait pas qui il était (appelant « inconnu »). La porte lit l'en-tête X-Porte-Appelant (CONTRAT.md § 3).
#  a) qui passe à la porte depuis 17:00 (heure de l'Est) : appelant, code, nombre ; comment Hermes et LiteLLM se nomment
#  b) gratuit-gemini vers GLM (Gemini rejeté) ; dernières mentions d'Ollama retirées ; relance, attente 300 s
#  c) un vrai appel par nom sous l'identité « sonde » (mini appel prévu par la porte), en-tête passé par LiteLLM (x-pass-)
E=~/empire-ia/etat; S="$E/diag_etape7c.txt"; : > "$S"; C=~/.cache/empire-ia-gitops; L=~/empire-ia/litellm-glm; U=litellm-glm.service
git -C "$C" fetch -q origin main; R=$(mktemp -d); git -C "$C" archive origin/main | tar -x -C "$R"
masque() { sed -E 's/((sk|key|token|secret|bearer)[^ :=]*[ :="]+)[^ ",]{6,}/\1***/Ig'; }
python3 - >> "$S" 2>&1 <<'PY'
import json, collections
c = collections.Counter()
for l in open("/home/godadmin/empire-ia/porte/logs/porte.jsonl", encoding="utf-8", errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if str(d.get("ts", "")) < "2026-12-15T17:00": continue
    c[(d.get("fournisseur"), d.get("appelant"), d.get("code"), d.get("statut"))] += 1
print("== a) porte depuis 17:00 HE : fournisseur | appelant | code | statut | nombre ==")
for k, v in sorted(c.items(), key=lambda x: -x[1])[:40]: print(" | ".join(map(str, k)), "|", v)
PY
{ echo "-- comment LiteLLM et Hermes se nomment --"
  grep -nE 'forward_client_headers|extra_headers|X-Porte|x-pass|master_key' "$L/config.yaml" | masque
  grep -rnE 'X-Porte-Appelant|appelant' ~/.hermes/config.yaml 2>/dev/null | head -5 | masque
  echo "litellm : $(curl -s -m 5 127.0.0.1:5798/health/readiness | python3 -c "import sys,json;print(json.load(sys.stdin).get(\"litellm_version\"))" 2>/dev/null)"; } >> "$S" 2>&1
cd "$L" || exit 1; cp config.yaml config.yaml.bak-20261215-etape7c
{ echo "== b) config =="; python3 "$R/amorcage/litellm_nettoyage_7c.py" config.yaml; echo "code $?"
  echo "lignes ollama/11435/gemini restantes : $(grep -ciE 'ollama|11435|gemini/' config.yaml)"; } >> "$S" 2>&1
if ! cmp -s config.yaml config.yaml.bak-20261215-etape7c; then
  systemctl --user restart "$U"; T0=$(date +%s)
  for i in $(seq 1 60); do curl -sf -m 3 127.0.0.1:5798/health/liveliness >/dev/null && break; sleep 5; done
  if curl -sf -m 5 127.0.0.1:5798/health/liveliness >/dev/null; then echo "vivant après $(( $(date +%s) - T0 )) s" >> "$S"
  else echo "PAS VIVANT après 300 s : config de l'étape 7b remise" >> "$S"; cp config.yaml.bak-20261215-etape7c config.yaml; systemctl --user restart "$U"; sleep 210; fi
else echo "config inchangée, pas de relance" >> "$S"; T0=$(date +%s); fi
MK=$(python3 -c "import yaml;print((yaml.safe_load(open('config.yaml')).get('general_settings') or {}).get('master_key') or '')")
case "$MK" in os.environ/*) V=${MK#os.environ/}; P=$(systemctl --user show "$U" -p MainPID --value)
  MK=$(tr '\0' '\n' < /proc/$P/environ 2>/dev/null | grep "^$V=" | cut -d= -f2-);; esac
echo "== c) un vrai appel par nom, appelant « sonde » ==" >> "$S"
for M in glm-5-3-flash-uncensored gratuit libre-qwen gratuit-qwen gratuit-gemini; do
  B=$(curl -s -m 90 -w '\n%{http_code}' 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' \
    -H 'x-pass-x-porte-appelant: sonde' ${MK:+-H "Authorization: Bearer $MK"} \
    -d "{\"model\":\"$M\",\"max_tokens\":20,\"messages\":[{\"role\":\"user\",\"content\":\"Réponds seulement : OK\"}]}")
  echo "$M : HTTP $(echo "$B" | tail -1) | $(echo "$B" | head -n -1 | python3 -c 'import sys,json
t=sys.stdin.read()
try: d=json.loads(t); print("modèle", d["model"], "| réponse", (d["choices"][0]["message"]["content"] or "").strip()[:40])
except Exception: print("erreur", t.replace("\n"," ")[:220])' | masque)" >> "$S"; done
python3 - "$T0" >> "$S" 2>&1 <<'PY'
import json, sys, datetime
t0 = datetime.datetime.fromtimestamp(int(sys.argv[1])).isoformat(timespec="seconds")
print("== porte : ce qu'elle a vu depuis la relance ==")
for l in open("/home/godadmin/empire-ia/porte/logs/porte.jsonl", encoding="utf-8", errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if str(d.get("ts", "")) >= t0 and d.get("fournisseur") == "ghost":
        print(d.get("ts"), d.get("appelant"), d.get("modele"), d.get("code"), d.get("statut"))
PY
# d) inventaire brut de tout ce qui est installé (le générateur du registre ajoute seul ce qui manque) + 2 faits pour agentgateway
I=~/empire-ia/etat/inventaire_brut.txt
{ echo "# inventaire brut $(date -u +%FT%TZ) ($(hostname))"
  for f in ~/empire-ia/vole/*; do echo "vole|$(basename "$f")"; done
  for v in ~/empire-ia/vole/_venvs/*/ ~/empire-ia/vole/.venv-*/; do [ -x "$v/bin/pip" ] || continue; b=$(basename "$v"); echo "venv|$b"
    "$v/bin/pip" list --not-required --format=freeze 2>/dev/null | cut -d= -f1 | sed "s#^#pip|$b/#"; done
  systemctl --user list-unit-files --type=service,timer --no-legend 2>/dev/null | awk '{print "systemd-user|"$1}'
  for u in /etc/systemd/system/*.service /etc/systemd/system/*.timer; do [ -f "$u" ] && echo "systemd|$(basename "$u")"; done
  docker ps -a --format 'docker|{{.Names}} ({{.Image}})' 2>/dev/null
  command -v nomad >/dev/null && nomad job status -short 2>/dev/null | awk 'NR>1{print "nomad|"$1}'
  for d in ~/.hermes/plugins/* ~/.hermes/skills/*; do [ -e "$d" ] && echo "hermes|$(basename "$d")"; done
  for d in /opt/*; do echo "opt|$(basename "$d")"; done; } > "$I" 2>/dev/null
echo "== d) inventaire brut : $(grep -vc '^#' "$I") lignes dans etat/inventaire_brut.txt ==" >> "$S"
{ echo "-- pour agentgateway : noms de modèles LiteLLM --"
  python3 -c "import yaml;[print(' ',e['model_name'],'=',e['litellm_params'].get('model'),'|',e['litellm_params'].get('api_base','')) for e in yaml.safe_load(open('$L/config.yaml'))['model_list']]"
  echo "-- pour agentgateway : adresse amont de Ghost derrière la porte 5799 --"
  for c in /opt/porte/config.json ~/empire-ia/porte/config.json; do [ -r "$c" ] && python3 -c "import json,sys;d=json.load(open(sys.argv[1]));f=d.get('fournisseurs',d.get('providers',{}));g=f.get('ghost',{}) if isinstance(f,dict) else {};print(' ',sys.argv[1],':',g.get('url') or g.get('base_url') or g.get('base') or {k:v for k,v in g.items() if 'cle' not in k.lower() and 'key' not in k.lower()})" "$c"; done; } >> "$S" 2>&1
cp "$R/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md && echo "registre posé : $(grep -c "^| [0-9]" ~/empire-ia/etat/registre_modules.md) modules" >> "$S"
rm -rf -- "${R:?}"; cat "$S"
