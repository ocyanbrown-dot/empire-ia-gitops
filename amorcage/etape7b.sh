# Étape 7b : LiteLLM sans Ollama, pour de vrai cette fois (à l'étape 6, 90 s d'attente < 196 s de démarrage).
#  a) libre-qwen, gratuit, gratuit-qwen pointent vers GLM ; replis qwen retirés (aucun repli, règle d'Ocyan)
#  b) relance, attente jusqu'à 300 s ; retour à l'ancienne config seulement si LiteLLM ne répond pas
#  c) preuve : un vrai appel par nom, réponse et moteur réellement utilisés notés
E=~/empire-ia/etat; S="$E/diag_etape7b.txt"; : > "$S"; C=~/.cache/empire-ia-gitops; L=~/empire-ia/litellm-glm; U=litellm-glm.service
git -C "$C" fetch -q origin main; R=$(mktemp -d); git -C "$C" archive origin/main | tar -x -C "$R"
cd "$L" || exit 1
cp config.yaml config.yaml.bak-20261215-etape7b
{ echo "== a) config =="; python3 "$R/amorcage/litellm_sans_ollama.py" config.yaml; echo "code $?"
  echo "lignes ollama/11435 restantes : $(grep -cE 'ollama|11435' config.yaml)"; } >> "$S" 2>&1
systemctl --user restart "$U"; T0=$(date +%s)
for i in $(seq 1 60); do curl -sf -m 3 127.0.0.1:5798/health/liveliness >/dev/null && break; sleep 5; done
if curl -sf -m 5 127.0.0.1:5798/health/liveliness >/dev/null; then echo "== b) vivant après $(( $(date +%s) - T0 )) s, nouvelle config ==" >> "$S"
else echo "== b) PAS VIVANT après 300 s : ancienne config remise ==" >> "$S"; cp config.yaml.bak-20261215-etape7b config.yaml; systemctl --user restart "$U"
  journalctl --user -u "$U" --since "@$T0" --no-pager -o cat | grep -iE 'error|exception' | tail -15 | cut -c1-200 >> "$S"; fi
# clé maîtresse : lue dans la config ou dans l'environnement du processus, jamais écrite dans le fichier
MK=$(python3 -c "import yaml;print((yaml.safe_load(open('config.yaml')).get('general_settings') or {}).get('master_key') or '')")
case "$MK" in os.environ/*) V=${MK#os.environ/}; P=$(systemctl --user show "$U" -p MainPID --value)
  MK=$(tr '\0' '\n' < /proc/$P/environ 2>/dev/null | grep "^$V=" | cut -d= -f2-);; esac
echo "== c) un vrai appel par nom (clé : $([ -n "$MK" ] && echo trouvée || echo aucune)) ==" >> "$S"
for M in glm-5-3-flash-uncensored gratuit libre-qwen gratuit-qwen; do
  H=$(mktemp); B=$(curl -s -m 60 -D "$H" -o - -w '\n%{http_code}' 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' \
    ${MK:+-H "Authorization: Bearer $MK"} -d "{\"model\":\"$M\",\"max_tokens\":20,\"messages\":[{\"role\":\"user\",\"content\":\"Réponds seulement : OK\"}]}")
  CODE=$(echo "$B" | tail -1)
  echo "$M : HTTP $CODE | modèle rendu : $(echo "$B" | head -n -1 | python3 -c 'import sys,json
try: d=json.load(sys.stdin); print(d.get("model"), "|", (d["choices"][0]["message"]["content"] or "")[:40].replace("\n"," "))
except Exception as e: print("pas de réponse lisible :", sys.stdin.read()[:120])') | base : $(grep -i '^x-litellm-model-api-base' "$H" | cut -d' ' -f2 | tr -d '\r')" >> "$S"
  rm -f "$H"; done
echo "journal depuis la relance (erreurs) :" >> "$S"
journalctl --user -u "$U" --since "@$T0" --no-pager -o cat | grep -iE 'ollama|11435|error' | tail -8 | cut -c1-200 >> "$S"
cp "$R/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md && echo "registre posé : $(grep -c "^| [0-9]" ~/empire-ia/etat/registre_modules.md) modules" >> "$S"
rm -rf -- "${R:?}"; cat "$S"
