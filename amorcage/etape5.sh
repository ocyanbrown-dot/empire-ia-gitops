# Étape 5 (décisions d'Ocyan 15/12 21:21 et 21:24) :
#  a) souvenirs Mem0 -> Honcho, avec preuve, AVANT d'arrêter Mem0 (données gardées sur disque)
#  b) plus de LLM sur le processeur de la tour : tunnel tour-ollama (VPS) et Ollama (tour) arrêtés, modèles gardés
#  c) sondes Gatus des modules retirés enlevées, table des sondes à jour, commit avec la raison
E=~/empire-ia/etat; S="$E/diag_etape5.txt"; : > "$S"; C=~/.cache/empire-ia-gitops
git -C "$C" fetch -q origin main
B=~/sauvegardes/mem0-$(date +%Y%m%d-%H%M); mkdir -p "$B"
for f in mem0_export.py honcho_import.py; do git -C "$C" show origin/main:amorcage/$f > "$B/$f"; done
# a1) sauvegarde : copie complète du dossier Mem0 (la copie sert aussi à lire sans toucher au service)
cp -a ~/empire-ia/vole/mem0_data "$B/mem0_data" && echo "sauvegarde : $B ($(du -sh "$B/mem0_data" | cut -f1))" >> "$S"
# a2) export avec le SDK officiel mem0ai
~/empire-ia/vole/_venvs/mem0/bin/python -I "$B/mem0_export.py" "$B/mem0_data" "$B/mem0_export.json" >> "$S" 2>&1; echo "export code $?" >> "$S"
# a3) SDK officiel honcho-ai 2.11.0 (même version d'API que le serveur Honcho 3.8.0) dans son propre venv
V=~/empire-ia/vole/_venvs/honcho
if [ ! -x "$V/bin/python" ]; then
  if command -v uv >/dev/null; then uv venv -q "$V" && uv pip install -q -p "$V/bin/python" honcho-ai==2.11.0
  else python3 -m venv "$V" && "$V/bin/pip" install -q honcho-ai==2.11.0; fi >> "$S" 2>&1
fi
echo "honcho-ai $("$V/bin/python" -c 'import importlib.metadata as m;print(m.version("honcho-ai"))' 2>&1)" >> "$S"
# a4) import + preuve (nombres égaux et tous les textes retrouvés), code 0 seulement si tout concorde
"$V/bin/python" -I "$B/honcho_import.py" "$B/mem0_export.json" >> "$S" 2>&1; P=$?; echo "import code $P" >> "$S"
cd ~/empire-ia || exit 1
if [ "$P" = 0 ]; then
  # a5) seulement après la preuve : Mem0 arrêté et désactivé (données gardées dans vole/mem0_data et $B)
  systemctl --user disable --now mem0-memoire.service >> "$S" 2>&1
  ~/empire-ia/vole/_venvs/mem0/bin/python -I -c 'import sys
from qdrant_client import QdrantClient
print("après arrêt, qdrant vivant :", QdrantClient(path=sys.argv[1]).count("ocyan", exact=True).count)' ~/empire-ia/vole/mem0_data/qdrant >> "$S" 2>&1
  sed -i '/name: l02-mem0-http,/d; /name: l02-memoire-mem0,/d' services/gatus/conf.d/lot-1-10.yaml
  M0="mem0"
else
  echo "MEM0 PAS ARRÊTÉ : la preuve ne concorde pas, voir plus haut" >> "$S"; M0=""
fi
# b) LLM hors de la tour
systemctl --user disable --now tour-ollama.service >> "$S" 2>&1
sed -i '/name: l24-ollama-libre-http,/d; /name: l24-libre-abliterate,/d' services/gatus/conf.d/lot-21-30.yaml
echo "== Tour : Ollama (sudo peut demander le mot de passe de la tour) =="
ssh -t tour 'systemctl --user disable --now ollama.service 2>/dev/null; command -v docker >/dev/null && docker ps -a --format "{{.Names}}" | grep -qx ollama && docker update --restart=no ollama && docker stop ollama; if systemctl is-enabled -q ollama.service 2>/dev/null || systemctl is-active -q ollama.service; then sudo systemctl disable --now ollama.service; fi'
{ echo "== Tour après =="; ssh -o BatchMode=yes tour 'echo "ollama système : $(systemctl is-active ollama.service) / $(systemctl is-enabled ollama.service 2>&1)"; echo "ollama user : $(systemctl --user is-active ollama.service)"; echo "port 11434 : $(ss -ltnH "sport = :11434" | wc -l) écoute(s)"; pgrep -a ollama || echo "aucun processus ollama"; du -sh /usr/share/ollama/.ollama/models ~/.ollama/models 2>/dev/null'
  echo "== VPS : 11434 =="; ss -ltnH "sport = :11434" | wc -l
  echo "== Qui appelle encore 11434 / ollama / mem0 / 5818 (à router vers GLM ou Honcho) =="
  grep -rIlE '11434|ollama|5818|mem0' ~/.hermes/config.yaml ~/.hermes/agent-hooks ~/.hermes/cron/jobs.json ~/empire-ia/config ~/empire-ia/scripts ~/empire-ia/services ~/empire-ia/litellm-glm ~/.config/systemd/user --exclude-dir=.git 2>/dev/null | head -40
  for f in ~/.hermes/agent-hooks/jev_pre_llm.py ~/empire-ia/vole/lot-1-10/pointer.sh ~/empire-ia/vole/lot-21-30/pointer.sh; do echo "-- $f"; grep -nE '11434|ollama|5818|mem0|l02|l24' "$f" 2>/dev/null | cut -c1-200; done
  grep -rnE 'api_base.*11434|ollama' ~/empire-ia/litellm-glm 2>/dev/null | grep -vi key | cut -c1-200 | head -20
} >> "$S" 2>&1
# c) table des sondes : les modules retirés n'ont plus de sonde
JQ=$HOME/.local/bin/jq; T=config/sondes_modules.json
"$JQ" --indent 2 --arg m0 "$M0" '.modules |= map(select(.nom != "ollama" and .nom != $m0))' "$T" > "$T.tmp" && mv "$T.tmp" "$T"
sleep 20
echo "== Gatus après rechargement : sondes l02/l24 restantes =="  >> "$S"
curl -s -m 10 127.0.0.1:8090/api/v1/endpoints/statuses | "$JQ" -r '.[] | select(.name | test("^l0?2-|^l24-")) | .key' >> "$S" 2>&1
echo "rouges : $(curl -s -m 10 127.0.0.1:8090/api/v1/endpoints/statuses | "$JQ" '[.[] | select(.results[-1].success == false)] | length')" >> "$S"
git add services/gatus/conf.d/lot-1-10.yaml services/gatus/conf.d/lot-21-30.yaml "$T"
if [ -n "$M0" ]; then QUOI="Mem0 (souvenirs dans Honcho) et Ollama de la tour"; else QUOI="Ollama de la tour (Mem0 gardé : preuve non concordante)"; fi
git -c user.name="Hermes" -c user.email="hermes@empire.local" commit -q -m "Modules retirés : $QUOI

Pourquoi : décisions d'Ocyan le 15/12 à 21:21 (« pas de llm sur le processeur de la tour ») et 21:24
(« arrête Mem0 », « tu transfères les souvenirs dans Honcho »). Souvenirs exportés avec mem0ai,
importés avec honcho-ai dans la session import-mem0-20261215, preuve dans etat/diag_etape5.txt.
Données Mem0 et modèles Ollama gardés sur disque. Sondes l02 et l24 retirées de Gatus.
Décrit aussi dans le dépôt empire-ia-gitops (rôle modules_retires)." </dev/null && echo "empire-ia : COMMITÉ $(git rev-parse --short HEAD)" >> "$S"
cd ~/.config/systemd/user && git add -A && git -c user.name="Hermes" -c user.email="hermes@empire.local" commit -q -m "Unités désactivées : $QUOI (décisions d'Ocyan 15/12 21:21 et 21:24)" </dev/null && echo "systemd-user : COMMITÉ $(git rev-parse --short HEAD)" >> "$S"
echo; cat "$S" | grep -vE '^/home/.*\.venv' | head -80
