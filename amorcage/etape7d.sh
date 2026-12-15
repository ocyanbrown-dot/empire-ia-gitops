# Étape 7d : rendre GLM à Hermes. Diag 7c : depuis 17:00, la porte a refusé 52 appels « inconnu » (403). Hermes appelle GLM
# par LiteLLM (fournisseur ghost, 127.0.0.1:5798) sans nom d'appelant ; la porte n'admet un appel sans nom que si le drapeau
# de bascule (/var/lib/empire-bascule/bascule_glm.json) est actif et a moins de 600 s (CONTRAT de la porte, cas d).
# Et LiteLLM ne transmet pas l'en-tête X-Porte-Appelant (ni le tos_production du fournisseur ghost-tos de Hermes).
#  a) état du drapeau de bascule et du programme qui le tient à jour
#  b) relance ce programme s'il est arrêté (unité utilisateur : pas de sudo) ; une unité système est seulement signalée
#  c) LiteLLM transmet l'en-tête X-Porte-Appelant (réglage officiel forward_client_headers_to_llm_api), relance, 300 s max
#  d) preuves : un appel sans nom, un appel tos_production ; ce que la porte a vu ; derniers appels de Hermes
E=~/empire-ia/etat; S="$E/diag_etape7d.txt"; : > "$S"; C=~/.cache/empire-ia-gitops; L=~/empire-ia/litellm-glm; U=litellm-glm.service
git -C "$C" fetch -q origin main; R=$(mktemp -d); git -C "$C" archive origin/main | tar -x -C "$R"
F=/var/lib/empire-bascule/bascule_glm.json
drapeau() { python3 - "$F" <<'PY'
import json, os, sys, time
f = sys.argv[1]
try:
    d = json.load(open(f)); age = int(time.time() - os.path.getmtime(f))
    print(f"  drapeau : actif={d.get('actif')} | âge {age} s (limite 600) | {', '.join(f'{k}={v}' for k, v in d.items() if k != 'actif' and not any(x in k.lower() for x in ('cle','key','token')))[:300]}")
except Exception as e: print("  drapeau illisible :", type(e).__name__, e)
PY
}
{ echo "== a) drapeau de bascule =="; ls -l "$F" 2>&1; drapeau
  echo "-- programmes qui l'écrivent --"; grep -rl "bascule_glm.json" ~/empire-ia ~/.local/bin --include=*.py --include=*.sh 2>/dev/null | grep -v '\.bak\|avant' | head
  echo "-- unités bascule (utilisateur) --"; systemctl --user list-units --all --no-legend 2>/dev/null | grep -i bascule
  echo "-- unités bascule (système) --"; systemctl list-units --all --no-legend 2>/dev/null | grep -i bascule; } >> "$S" 2>&1
echo "== b) relance du programme de bascule (unités utilisateur arrêtées seulement) ==" >> "$S"
for t in $(systemctl --user list-units --all --no-legend --plain 2>/dev/null | awk 'tolower($1) ~ /bascule/ && $1 ~ /\.timer$/ && $3 != "active" {print $1}'); do
  systemctl --user enable --now "$t" >> "$S" 2>&1; echo "  relancé : $t" >> "$S"; systemctl --user start "${t%.timer}.service" >> "$S" 2>&1; done
sleep 20; drapeau >> "$S" 2>&1
cd "$L" || exit 1; cp config.yaml config.yaml.bak-20261215-etape7d
{ echo "== c) LiteLLM transmet le nom d'appelant =="; python3 "$R/amorcage/litellm_entetes_7d.py" config.yaml; echo "code $?"; } >> "$S" 2>&1
if ! cmp -s config.yaml config.yaml.bak-20261215-etape7d; then
  systemctl --user restart "$U"; T0=$(date +%s)
  for i in $(seq 1 60); do curl -sf -m 3 127.0.0.1:5798/health/liveliness >/dev/null && break; sleep 5; done
  if curl -sf -m 5 127.0.0.1:5798/health/liveliness >/dev/null; then echo "vivant après $(( $(date +%s) - T0 )) s" >> "$S"
  else echo "PAS VIVANT après 300 s : config de l'étape 7c remise" >> "$S"; cp config.yaml.bak-20261215-etape7d config.yaml; systemctl --user restart "$U"; sleep 210; fi
else echo "config inchangée, pas de relance" >> "$S"; T0=$(date +%s); fi
echo "== d) preuves (modèle glm-5-3-flash-uncensored, 20 jetons) ==" >> "$S"
for A in "" tos_production; do
  B=$(curl -s -m 90 -w '\n%{http_code}' 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' ${A:+-H "X-Porte-Appelant: $A"} \
    -d '{"model":"glm-5-3-flash-uncensored","max_tokens":20,"messages":[{"role":"user","content":"Réponds seulement : OK"}]}')
  echo "appelant ${A:-aucun} : HTTP $(echo "$B" | tail -1) | $(echo "$B" | head -n -1 | python3 -c 'import sys,json
t=sys.stdin.read()
try: d=json.loads(t); print("modèle", d["model"], "| réponse", (d["choices"][0]["message"]["content"] or "").strip()[:40])
except Exception: print("erreur", t.replace("\n"," ")[:200])')" >> "$S"; done
python3 - "$T0" >> "$S" 2>&1 <<'PY'
import json, sys, datetime, collections
t0 = datetime.datetime.fromtimestamp(int(sys.argv[1])).isoformat(timespec="seconds")
c = collections.Counter(); lignes = []
for l in open("/home/godadmin/empire-ia/porte/logs/porte.jsonl", encoding="utf-8", errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if str(d.get("ts", "")) >= t0 and d.get("fournisseur") == "ghost":
        c[(d.get("appelant"), d.get("code"))] += 1; lignes.append(f'{d.get("ts")} {d.get("appelant")} {d.get("code")} {d.get("statut")}')
print("-- porte depuis la relance : appelant | code | nombre --")
for k, v in c.most_common(): print(f"  {k[0]} | {k[1]} | {v}")
print("\n".join(lignes[-8:]))
PY
{ echo "-- derniers refus vus par Hermes --"; grep -rhE "PORTE|403|PermissionDenied" ~/.hermes/logs 2>/dev/null | tail -5 | cut -c1-220; } >> "$S"
cp "$R/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md
rm -rf -- "${R:?}"; echo "fin : $(date -u +%FT%TZ)" >> "$S"
