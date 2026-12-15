# Étape 6 : finir le retrait d'Ollama et de Mem0, puis ansible-core à jour et contrôle à blanc complet.
#  a) tour : trouver ce qui relance « ollama serve » hors systemd et l'arrêter pour de bon (modèles gardés)
#  b) VPS : tunnel vers l'Ollama de la tour (11435) désactivé
#  c) LiteLLM : plus aucune cible Ollama ; les noms appelés pointent vers GLM ; replis qwen retirés
#  d) Gatus : sonde production l02 retirée ; preuve qu'aucune sonde l02/l24 ne reste
#  e) code qui appelle encore Mem0 ou Ollama : lignes exactes notées pour l'étape 7
#  f) ansible-core 2.21.7 (pip, méthode officielle) + collections figées + contrôle à blanc
E=~/empire-ia/etat; S="$E/diag_etape6.txt"; : > "$S"; C=~/.cache/empire-ia-gitops; JQ=$HOME/.local/bin/jq
git -C "$C" fetch -q origin main; R=$(mktemp -d); git -C "$C" archive origin/main | tar -x -C "$R"
qui_ecoute() { ss -ltnpH "sport = :$1" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
# a) tour (sudo peut demander le mot de passe de la tour)
echo "== Tour : qui lance ollama serve =="
ssh -t tour 'P=$(pgrep -x ollama | head -1); [ -z "$P" ] && P=$(pgrep -f "ollama serve" | head -1)
if [ -z "$P" ]; then echo "aucun ollama qui tourne"; else
  ps -o pid,ppid,user,lstart,args -p "$P"; echo "cgroup : $(cat /proc/$P/cgroup)"; PP=$(ps -o ppid= -p "$P" | tr -d " "); echo "parent : $(ps -o pid=,args= -p "$PP")"
  (lspci 2>/dev/null | grep -iE "vga|3d|nvidia|amd" ; nvidia-smi -L 2>/dev/null) | head -3; ollama ps 2>/dev/null | head -5
  echo "crontab : $(crontab -l 2>/dev/null | grep -i ollama)"; grep -ril ollama ~/.config/autostart ~/.profile ~/.bashrc 2>/dev/null
  systemctl list-units --all --no-legend 2>/dev/null | grep -i ollama; systemctl --user list-units --all --no-legend 2>/dev/null | grep -i ollama
  U=$(grep -o "[^/]*\.service" /proc/$P/cgroup | head -1); echo "unité : ${U:-aucune (lancé à la main)}"
  if grep -q "/user.slice/.*/user@" /proc/$P/cgroup && [ -n "$U" ]; then systemctl --user disable --now "$U"
  elif [ -n "$U" ]; then sudo systemctl disable --now "$U"; fi
  sudo systemctl mask ollama.service 2>/dev/null; kill "$P" 2>/dev/null || sudo kill "$P"; sleep 5
fi
echo "après : $(ss -ltnH "sport = :11434" | wc -l) écoute sur 11434 ; ollama.service $(systemctl is-enabled ollama.service 2>&1)"; pgrep -a ollama || echo "aucun processus ollama"' 2>&1 | tee -a "$S"
# b) VPS : tunnel 11435
{ echo "== VPS : tunnel 11435 =="; P=$(qui_ecoute 11435)
  if [ -n "$P" ]; then U=$(ps -o uunit= -p "$P" | tr -d ' '); echo "$U : $(tr '\0' ' ' < /proc/$P/cmdline | cut -c1-200)"
    if [ -n "$U" ] && [ "$U" != "-" ] && ! systemctl --user cat "$U" | grep -E '^ExecStart' | grep -qE ' -R |4200|8642|5799'; then systemctl --user disable --now "$U" 2>&1; echo "désactivé : $U"
    else echo "PAS TOUCHÉ : l'unité porte aussi autre chose"; fi
  else echo "rien n'écoute sur 11435"; fi
  grep -l 11435 ~/.config/systemd/user/*.service 2>/dev/null
  echo "11435 après : $(ss -ltnH 'sport = :11435' | wc -l)"; } >> "$S" 2>&1
# c) LiteLLM
cd ~/empire-ia/litellm-glm || exit 1
cp config.yaml config.yaml.bak-20261215-etape6
{ echo "== LiteLLM =="; python3 "$R/amorcage/litellm_sans_ollama.py" config.yaml; echo "code $?"; } >> "$S" 2>&1
P=$(qui_ecoute 5798)
if [ -n "$P" ]; then
  U=$(ps -o uunit= -p "$P" | tr -d ' '); SU=$(ps -o unit= -p "$P" | tr -d ' '); N=$(ps -o comm= -p "$P")
  if [ -n "$U" ] && [ "$U" != "-" ]; then systemctl --user restart "$U" && echo "LiteLLM redémarré : $U" >> "$S"
  elif [ "$N" = "docker-proxy" ]; then echo "LiteLLM dans Docker : pas redémarré (conteneur à identifier)" >> "$S"
  elif [ -n "$SU" ] && [ "$SU" != "-" ]; then sudo systemctl restart "$SU" && echo "LiteLLM redémarré : $SU" >> "$S"; fi
else echo "rien n'écoute sur 5798 avant le redémarrage" >> "$S"; fi
for i in $(seq 1 30); do curl -sf -m 3 127.0.0.1:5798/health/liveliness >/dev/null && break; sleep 3; done
echo "LiteLLM vivant : $(curl -s -m 5 127.0.0.1:5798/health/liveliness)" >> "$S"
if ! curl -sf -m 5 127.0.0.1:5798/health/liveliness >/dev/null && [ -n "$P" ]; then
  cp config.yaml.bak-20261215-etape6 config.yaml; echo "LITELLM NE REPART PAS : ancienne config remise" >> "$S"
  if [ -n "$U" ] && [ "$U" != "-" ]; then systemctl --user restart "$U"; elif [ -n "$SU" ] && [ "$SU" != "-" ] && [ "$N" != "docker-proxy" ]; then sudo systemctl restart "$SU"; fi
fi
# d) Gatus
cd ~/empire-ia || exit 1
grep -nE 'name: l(02|24)-' services/gatus/conf.d/prod-1-10.yaml >> "$S"
sed -i -E '/^ *- \{name: l(02|24)-/d' services/gatus/conf.d/prod-1-10.yaml
sleep 20
{ echo "== Gatus : sondes l02/l24 restantes (vide = bon) =="
  curl -s -m 10 127.0.0.1:8090/api/v1/endpoints/statuses | "$JQ" -r '.[] | select(.name | test("^l0?2-|^l24-")) | .key'
  echo "rouges : $(curl -s -m 10 127.0.0.1:8090/api/v1/endpoints/statuses | "$JQ" -r '[.[] | select(.results[-1].success == false) | .key] | join(", ")')"; } >> "$S" 2>&1
# e) lignes exactes du code qui appelle encore Mem0 ou Ollama (patch à l'étape 7)
{ echo "== Code qui appelle encore Mem0/Ollama =="
  for f in ~/.hermes/agent-hooks/jev_pre_llm.py ~/.hermes/agent-hooks/jev_routes.py scripts/routeur_modeles.py scripts/crochet_fond.py scripts/contradicteur.py scripts/banc_refus.py scripts/cadre/avancement_cadre.py vole/lot-1-10/pointer.sh vole/lot-21-30/pointer.sh; do
    echo "-- $f"; grep -nE -B2 -A3 '5818|mem0|11434|11435|ollama|qwen|l02|l24' "$f" 2>/dev/null | cut -c1-220 | head -40; done
  echo "-- config/branchements.json"; "$JQ" -c '.. | objects | select(tostring | test("mem0|ollama|11434|11435|qwen"; "i"))' config/branchements.json 2>/dev/null | cut -c1-300 | head -10; } >> "$S" 2>&1
git add services/gatus/conf.d/prod-1-10.yaml litellm-glm/config.yaml 2>/dev/null
git -c user.name="Hermes" -c user.email="hermes@empire.local" commit -q -m "LiteLLM sans Ollama, sonde production l02 retirée

Pourquoi : Ocyan 15/12 21:21 « pas de llm sur le processeur de la tour ». Les noms libre-qwen, gratuit et
gratuit-qwen pointent vers GLM (règle d'Ocyan 15/12 08:37 : appels qwen -> GLM), replis qwen retirés
(aucun repli). Mem0 retiré à l'étape 5 : sa sonde production l02 n'a plus de sens." </dev/null && echo "empire-ia : COMMITÉ $(git rev-parse --short HEAD)" >> "$S"
cd ~/.config/systemd/user && git add -A && git -c user.name="Hermes" -c user.email="hermes@empire.local" commit -q -m "Tunnel 11435 vers l'Ollama de la tour désactivé (Ocyan 15/12 21:21)" </dev/null && echo "systemd-user : COMMITÉ $(git rev-parse --short HEAD)" >> "$S"
# f) ansible-core 2.21.7 par pip dans son propre venv (Ubuntu donne 2.16.3, trop vieux)
A=~/.local/share/ansible-core; V=2.21.7
python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))' || V=2.19.9
if [ ! -x "$A/bin/ansible-pull" ] || ! "$A/bin/ansible" --version | head -1 | grep -q "$V"; then
  if command -v uv >/dev/null; then rm -rf -- "${A:?}" && uv venv -q "$A" && uv pip install -q -p "$A/bin/python" "ansible-core==$V"
  else python3 -m venv --clear "$A" && "$A/bin/pip" install -q "ansible-core==$V"; fi >> "$S" 2>&1
fi
for b in ansible ansible-playbook ansible-pull ansible-galaxy ansible-config ansible-inventory ansible-doc; do ln -sf "$A/bin/$b" ~/.local/bin/$b; done
{ echo "== ansible =="; ~/.local/bin/ansible --version | head -2
  ~/.local/bin/ansible-galaxy collection install -r "$R/requirements.yml" 2>&1 | tail -6
  ~/.local/bin/ansible-galaxy collection list 2>/dev/null | grep -E 'community.general|artis3n|ansible.windows|community.windows'; } >> "$S" 2>&1
cd "$R" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml --limit vps,tour --skip-tags root --check --diff site.yml > "$E/check_etape6.txt" 2>&1
echo "contrôle à blanc code $? ; $(grep -E '^(vps|tour) ' "$E/check_etape6.txt" | tr -s ' ')" >> "$S"
grep -E '^(changed|fatal|failed):' "$E/check_etape6.txt" | head -20 >> "$S"
grep -iE '\[WARNING\]|DEPRECATION' "$E/check_etape6.txt" | sort -u | head -5 >> "$S"
cd ~ && rm -rf -- "$R"
echo; grep -vE '^/home/.*\.venv' "$S" | tail -60
