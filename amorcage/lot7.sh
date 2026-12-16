# Lot 7 (16/12, Ocyan 01:25 « OUI » aux services lourds sur la tour) : une commande, chantiers en parallèle, résumé à l'écran.
#  A. Prefect : le serveur quitte le VPS (2 cœurs, charge 9 à 16, « Prefect injoignable » depuis le 15/12) pour la tour
#     (4 cœurs, charge 1,3). Zéro perte : la base est copiée (l'original reste sur le VPS), on compte les exécutions avant
#     et après ; si le compte diffère ou si quoi que ce soit échoue, retour automatique au serveur du VPS.
#     Les appelants ne changent rien : 127.0.0.1:4200 du VPS mène à la tour par un tunnel autossh (-L).
#  B. agentgateway (en place depuis la relance du lot 6, 16/12 16:08) : chaque modèle répond-il encore, le repli sur refus
#     de LiteLLM (content_policy_fallbacks) existe-t-il dans agentgateway, et que lit bascule_glm.py (retour de Claude jeudi).
#     Lecture seule : rien ne redémarre LiteLLM.
#  C. Portable : le maillage voit-il 100.64.0.3 ? Si SSH répond, Nomad client s'installe (secteur seulement).
#  D. Mesure 60 s du VPS par unité systemd et par script, pour choisir les prochains déménagements. Lecture seule.
#  E. Ootto : Hermes voit-il les compétences ootto- (liens) ? Sinon les liens deviennent des copies.
#  F. Connecteur : un scan gitleaks prend 12 s sur le VPS chargé. Betterleaks (successeur annoncé par l'auteur de gitleaks,
#     mêmes options) est mesuré sur le même fichier ; il remplace gitleaks seulement s'il est plus rapide ET s'il attrape
#     un faux jeton de test. Sinon rien ne change. Retour automatique si le connecteur ne repart pas.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E" ~/.config/empire-ia
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
echo "lot 7 lancé $(date -u +%FT%TZ)" > "$E/resume_lot7.txt"
for p in $(pgrep -u "$USER" -f '^grep -rlI'); do [ "$(ps -o etimes= -p "$p" | tr -d ' ')" -gt 600 ] 2>/dev/null && kill "$p"; done

# ---------- A ----------
prefect() { local O="$E/lot7_prefect.txt"; : > "$O"
  local U=~/.config/systemd/user/prefect-server.service PH DB URLDB N0 N1 TH B=/tmp/lot7_prefect_$$.db
  [ -f ~/.config/empire-ia/prefect_sur_tour ] && { echo "DÉJÀ FAIT : le serveur Prefect tourne sur la tour" >> "$O"; return; }
  [ -f "$U" ] || U=$(systemctl --user show prefect-server.service -p FragmentPath --value)
  echo "unité VPS : ${U:-introuvable}" >> "$O"
  PH=$(systemctl --user show prefect-server.service -p Environment --value | tr ' ' '\n' | grep -oP '^PREFECT_HOME=\K.*'); PH=${PH:-$HOME/.prefect}
  URLDB=$(systemctl --user show prefect-server.service -p Environment --value | tr ' ' '\n' | grep -oP '^PREFECT_(API|SERVER)_DATABASE_CONNECTION_URL=\K.*')
  [ -z "$URLDB" ] && URLDB=$(grep -hoP '(PREFECT_API_DATABASE_CONNECTION_URL|PREFECT_SERVER_DATABASE_CONNECTION_URL)\s*=\s*"?\K[^"]+' "$PH/profiles.toml" 2>/dev/null | head -1)
  case "$URLDB" in ''|*sqlite*) ;; *) echo "ARRÊT : la base n'est pas SQLite ($(echo "$URLDB" | sed -E 's#//[^@]*@#//***@#')), déménagement à faire autrement" >> "$O"; return;; esac
  DB=$(echo "$URLDB" | grep -oP 'sqlite\+aiosqlite:///\K.*'); DB=${DB:-$PH/prefect.db}
  [ -f "$DB" ] || { echo "ARRÊT : base introuvable ($DB)" >> "$O"; return; }
  echo "réglages de l'unité (pour mémoire) : $(systemctl --user show prefect-server.service -p Environment --value | masque | cut -c1-200)" >> "$O"
  local VV VT; VV=$(~/empire-ia/vole/_venvs/prefect/bin/prefect --version 2>/dev/null); VT=$(ssh -o BatchMode=yes -o ConnectTimeout=10 tour '~/.local/bin/prefect --version' 2>/dev/null)
  echo "Prefect VPS ${VV:-?} ; tour ${VT:-absent}" >> "$O"
  [ -n "$VT" ] && [ "$VV" = "$VT" ] || { echo "ARRÊT : versions différentes, rien n'a bougé" >> "$O"; return; }
  echo "santé VPS avant : $(curl -s -m 20 -o /dev/null -w '%{http_code}' 127.0.0.1:4200/api/health)" >> "$O"
  systemctl --user stop prefect-server.service prefect-tunnel-tour.service 2>>"$O"; sleep 3
  python3 - "$DB" "$B" >> "$O" 2>&1 <<'PY' || { echo "ÉCHEC copie : retour" >> "$O"; systemctl --user start prefect-server.service prefect-tunnel-tour.service; return; }
import sqlite3, sys
s = sqlite3.connect(sys.argv[1]); d = sqlite3.connect(sys.argv[2]); s.backup(d)
ok = d.execute("pragma integrity_check").fetchone()[0]
n = {t: d.execute(f"select count(*) from {t}").fetchone()[0] for t in ("flow_run", "task_run", "deployment")}
print(f"copie : intégrité {ok} ; exécutions {n['flow_run']} ; tâches {n['task_run']} ; déploiements {n['deployment']}")
open(sys.argv[2] + ".compte", "w").write(str(n["flow_run"]))
sys.exit(0 if ok == "ok" else 1)
PY
  N0=$(cat "$B.compte"); echo "taille de la base : $(du -h "$B" | cut -f1)" >> "$O"
  TH=$(ssh -o BatchMode=yes tour 'echo $HOME')
  retour() { echo "RETOUR AUTOMATIQUE au serveur du VPS ($1)" >> "$O"
    ssh -o BatchMode=yes tour 'systemctl --user disable --now prefect-server.service' >/dev/null 2>&1
    systemctl --user disable --now prefect-vers-tour.service >/dev/null 2>&1
    systemctl --user start prefect-server.service prefect-tunnel-tour.service; sleep 15
    echo "santé VPS après retour : $(curl -s -m 30 -o /dev/null -w '%{http_code}' 127.0.0.1:4200/api/health)" >> "$O"; rm -f "$B" "$B.compte"; }
  ssh -o BatchMode=yes tour 'mkdir -p ~/.prefect ~/.config/systemd/user ~/.config/empire-ia; for f in ~/.prefect/prefect.db*; do [ -e "$f" ] && mv "$f" "$f.avant-lot7"; done; true'
  scp -q -o BatchMode=yes "$B" tour:.prefect/prefect.db || { retour "copie vers la tour"; return; }
  git -C "$G" show origin/main:roles/prefect_serveur/templates/prefect-server.service.j2 | sed "s#{{ prefect_serveur_binaire }}#$TH/.local/bin/prefect#" \
    | ssh -o BatchMode=yes tour 'cat > ~/.config/systemd/user/prefect-server.service && systemctl --user daemon-reload && systemctl --user enable --now prefect-server.service' >>"$O" 2>&1
  local i s=000; for i in $(seq 1 36); do s=$(ssh -o BatchMode=yes tour 'curl -s -m 5 -o /dev/null -w "%{http_code}" 127.0.0.1:4200/api/health'); [ "$s" = 200 ] && break; sleep 5; done
  echo "santé tour : $s après $((i*5)) s" >> "$O"; [ "$s" = 200 ] || { ssh -o BatchMode=yes tour 'journalctl --user -u prefect-server -n 8 --no-pager' 2>&1 | masque | cut -c1-200 >> "$O"; retour "serveur de la tour muet"; return; }
  git -C "$G" show origin/main:roles/prefect_serveur/templates/prefect-vers-tour.service.j2 > ~/.config/systemd/user/prefect-vers-tour.service
  systemctl --user daemon-reload; systemctl --user enable --now prefect-vers-tour.service >>"$O" 2>&1
  for i in $(seq 1 12); do s=$(curl -s -m 5 -o /dev/null -w '%{http_code}' 127.0.0.1:4200/api/health); [ "$s" = 200 ] && break; sleep 5; done
  echo "santé 127.0.0.1:4200 du VPS (par le tunnel) : $s" >> "$O"; [ "$s" = 200 ] || { retour "tunnel"; return; }
  N1=$(curl -s -m 60 -X POST -H 'content-type: application/json' -d '{}' 127.0.0.1:4200/api/flow_runs/count)
  echo "exécutions : avant $N0 ; après $N1" >> "$O"; [ "$N0" = "$N1" ] || { retour "compte différent"; return; }
  systemctl --user disable prefect-server.service prefect-tunnel-tour.service >/dev/null 2>&1
  touch ~/.config/empire-ia/prefect_sur_tour; ssh -o BatchMode=yes tour 'touch ~/.config/empire-ia/prefect_serveur_ici'
  echo "DÉMÉNAGÉ $(date -u +%T) : serveur Prefect sur la tour, même adresse 127.0.0.1:4200 sur le VPS ; base du VPS gardée ($DB)" >> "$O"
  sleep 20; echo "travailleur de la tour : $(ssh -o BatchMode=yes tour 'systemctl --user is-active prefect-worker-tour.service')" >> "$O"
  echo "VPS sans le serveur, 2 min après : charge $(sleep 100; cut -d' ' -f1-3 /proc/loadavg)" >> "$O"; rm -f "$B" "$B.compte"; }

# ---------- B ----------
passerelle() { local O="$E/lot7_agentgateway.txt" C=~/.config/agentgateway; : > "$O"
  echo "agentgateway : $(systemctl --user is-active agentgateway.service) ; LiteLLM : $(systemctl --user is-active litellm-glm.service) ($(systemctl --user is-enabled litellm-glm.service 2>&1))" >> "$O"
  local n c; for n in $(tr ' ' '\n' < "$C/noms" | grep -v '\*' | grep .); do
    c=$(curl -s -o /dev/null -w '%{http_code}' -m 90 127.0.0.1:5798/v1/chat/completions -H 'content-type: application/json' -H 'X-Porte-Appelant: tos_production' \
      -d '{"model":"'"$n"'","messages":[{"role":"user","content":"Réponds seulement : ok"}],"max_tokens":5}'); echo "  $n | $c" >> "$O"; done
  echo "== repli sur refus : agentgateway (config_prod.yaml) ==" >> "$O"
  grep -n -iE 'fallback|repli|policy|refus|uncensored' "$C/config_prod.yaml" 2>/dev/null | head -12 | masque | cut -c1-160 >> "$O"
  echo "== repli sur refus : LiteLLM (gardé sur disque) ==" >> "$O"
  python3 -c "import yaml,sys;c=yaml.safe_load(open(sys.argv[1]));print((c.get('router_settings') or {}).get('content_policy_fallbacks'))" ~/empire-ia/litellm-glm/config.yaml 2>&1 | cut -c1-200 >> "$O"
  local f; f=$(find ~/empire-ia ~/.local/bin -maxdepth 3 -name 'bascule_glm.py' -not -path '*/_venvs/*' 2>/dev/null | head -1)
  echo "== bascule_glm.py ($f) : adresses et services ==" >> "$O"
  [ -n "$f" ] && grep -n -E '5798|5799|litellm|LiteLLM|agentgateway|base_url|systemctl' "$f" | head -14 | masque | cut -c1-170 >> "$O"; }

# ---------- C ----------
portable() { local O="$E/lot7_portable.txt" K=~/.ssh/empire_portable; : > "$O"
  echo "maillage : $(tailscale status 2>/dev/null | grep '100.64.0.3' | tr -s ' ' | cut -c1-140)" >> "$O"
  echo "ping maillage : $(timeout 20 tailscale ping -c 3 100.64.0.3 2>&1 | tail -1 | cut -c1-140)" >> "$O"
  echo "Headscale : $(timeout 20 headscale nodes list 2>&1 | grep -iE 'portable|100\.64\.0\.3|elitebook|desktop' | tr -s ' ' | cut -c1-160)" >> "$O"
  local R; R=$(ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=12 -o StrictHostKeyChecking=accept-new ocyan@100.64.0.3 hostname 2>&1 | tr -d '\r' | tail -1)
  echo "SSH vers le portable : $R" >> "$O"
  ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=12 ocyan@100.64.0.3 'whoami' >/dev/null 2>&1 || { echo "PORTABLE INJOIGNABLE : allumé, branché et réveillé ? Nomad pas installé" >> "$O"; return; }
  ( cd "$G" && ~/.local/bin/ansible-galaxy collection install -r requirements.yml >/dev/null 2>&1
    ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags portable 2>&1 ) > "$E/lot7_portable_ansible.log"
  grep -E '^portable +:' "$E/lot7_portable_ansible.log" | sed 's/^/Ansible /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot7_portable_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"
  sleep 20; echo "== appareils Nomad ==" >> "$O"; nomad node status -address=http://100.64.0.2:4646 2>&1 | head -6 >> "$O"; }

# ---------- D ----------
mesure() { local O="$E/lot7_mesure.txt"; : > "$O"
  echo "charge au départ : $(cut -d' ' -f1-3 /proc/loadavg)" >> "$O"
  echo "== unités systemd qui mangent le plus de processeur (60 s) ==" >> "$O"
  systemd-cgtop -b -n 2 -d 60 -P --order=cpu --depth=6 2>/dev/null | awk 'NR>1 && /^Control Group/{n++} n==2' | grep -vE '^Control Group|^/ ' | head -15 | cut -c1-150 >> "$O"
  echo "== minuteries de l'utilisateur qui partent souvent (5 min ou moins) ==" >> "$O"
  for t in $(systemctl --user list-timers --all --no-legend 2>/dev/null | grep -oE '[A-Za-z0-9@._-]+\.timer'); do
    local s; s=$(systemctl --user show "$t" -p TimersMonotonic -p TimersCalendar --value | tr '\n' ' ')
    echo "$s" | grep -qE 'OnUnitActiveUSec=([0-9]+s|[1-5]min)( |;)|\*:0?[0-9]/[1-5]|minutely|\*:\*' && echo "  $t : $(echo "$s" | grep -oE 'OnUnitActiveUSec=[^ ;]+|OnCalendar=[^;]+' | head -1)"; done >> "$O"
  echo "== crontab ==" >> "$O"; crontab -l 2>/dev/null | grep -vE '^#|^$' | cut -c1-140 >> "$O"
  echo "charge à la fin : $(cut -d' ' -f1-3 /proc/loadavg)" >> "$O"; }

# ---------- E ----------
ootto() { local O="$E/lot7_ootto.txt" S=~/.hermes/skills; : > "$O"
  local liens noms L vus=0 x; liens=$(find "$S" -maxdepth 1 -name 'ootto-*' -type l | wc -l); echo "liens ootto- : $liens" >> "$O"
  L=$(timeout 180 ~/.local/bin/hermes skills list 2>&1); echo "Hermes liste $(echo "$L" | wc -l) lignes" >> "$O"
  noms=$(find "$S" -maxdepth 1 -name 'ootto-*' -type l | head -5 | while read -r l; do grep -m1 -oP '^name:\s*\K.+' "$l/SKILL.md" 2>/dev/null; done)
  for x in $noms; do echo "$L" | grep -qF "$x" && vus=$((vus+1)); done; echo "sur 5 compétences ootto prises au hasard, Hermes en voit $vus" >> "$O"
  if [ "$vus" = 0 ] && [ "$liens" -gt 0 ] && [ "$(echo "$L" | wc -l)" -gt 10 ]; then
    find "$S" -maxdepth 1 -name 'ootto-*' -type l | while read -r l; do t=$(readlink -f "$l"); [ -d "$t" ] && rm "$l" && cp -r "$t" "$l"; done
    L=$(timeout 180 ~/.local/bin/hermes skills list 2>&1); vus=0; for x in $noms; do echo "$L" | grep -qF "$x" && vus=$((vus+1)); done
    echo "liens changés en copies (sources gardées dans vole/ootto-ai) : Hermes en voit maintenant $vus sur 5" >> "$O"; fi; }

# ---------- F ----------
connecteur() { local O="$E/lot7_connecteur.txt" D=~/empire-ia/vole/mcp-duet V=1.10.0; : > "$O"
  local F=$D/composite.py C=~/.cache/empire-outils/betterleaks-$V J tg tb rg rb fg fb
  mkdir -p "$C"; J=$(curl -s -m 30 "https://api.github.com/repos/betterleaks/betterleaks/releases/tags/v$V")
  local TU SU; TU=$(echo "$J" | grep -oE '"browser_download_url": *"[^"]+linux_(x64|amd64)\.tar\.gz"' | cut -d'"' -f4 | head -1)
  SU=$(echo "$J" | grep -oE '"browser_download_url": *"[^"]+checksums\.txt"' | cut -d'"' -f4 | head -1)
  [ -n "$TU" ] && [ -n "$SU" ] || { echo "Betterleaks v$V : archive ou sommes de contrôle introuvables, gitleaks gardé" >> "$O"; return; }
  ( cd "$C" && curl -sLO -m 120 "$TU" && curl -sLO -m 60 "$SU" && grep " $(basename "$TU")\$" "$(basename "$SU")" | sha256sum -c --quiet && tar xzf "$(basename "$TU")" betterleaks ) \
    || { echo "Betterleaks : somme de contrôle fausse ou téléchargement raté, gitleaks gardé" >> "$O"; return; }
  local jeton="ghp_$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 36)" A=(stdin --no-banner --no-color --redact -l error --exit-code 7)
  mesure() { local t0 t1; t0=$(date +%s.%N); timeout 120 "$1" "${A[@]}" < "$2" >/dev/null 2>&1; echo "$? $(awk -v a="$t0" -v b="$(date +%s.%N)" 'BEGIN{printf "%.1f", b-a}')"; }
  read -r rg tg < <(mesure "$D/outils/bin/gitleaks" "$E/resume_lot6.txt"); read -r rb tb < <(mesure "$C/betterleaks" "$E/resume_lot6.txt")
  fg=$(echo "token = $jeton" | timeout 120 "$D/outils/bin/gitleaks" "${A[@]}" >/dev/null 2>&1; echo $?); fb=$(echo "token = $jeton" | timeout 120 "$C/betterleaks" "${A[@]}" >/dev/null 2>&1; echo $?)
  echo "charge : $(cut -d' ' -f1-3 /proc/loadavg)" >> "$O"
  echo "gitleaks : fichier ordinaire ${tg} s (code $rg), faux jeton code $fg ; betterleaks $V : ${tb} s (code $rb), faux jeton code $fb" >> "$O"
  if [ "$rb" = 0 ] && [ "$fb" = 7 ] && awk -v a="$tb" -v b="$tg" 'BEGIN{exit !(a<b)}'; then
    cp -p "$F" "$F.avant-lot7" && install -m 0755 "$C/betterleaks" "$D/outils/bin/betterleaks" \
      && sed -i 's#^GITLEAKS = f"{ICI}/outils/bin/gitleaks".*#GITLEAKS = f"{ICI}/outils/bin/betterleaks"   # betterleaks/betterleaks v'"$V"' (sha256 verifie, lot 7) ; gitleaks garde a cote#' "$F"
    systemctl --user restart mcp-duet.service; sleep 10
    local h; h=$(curl -s -o /dev/null -w '%{http_code}' -m 30 -X POST 127.0.0.1:8765/mcp -H 'content-type: application/json' -H 'accept: application/json, text/event-stream' \
      -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"lot7","version":"1"}}}')
    if [ "$(systemctl --user is-active mcp-duet.service)" = active ] && [ "$h" = 200 ]; then echo "CONNECTEUR : betterleaks en place (gitleaks gardé à côté)" >> "$O"
    else cp -p "$F.avant-lot7" "$F"; systemctl --user restart mcp-duet.service; echo "RETOUR à gitleaks (connecteur muet, code $h)" >> "$O"; fi
  else echo "CONNECTEUR : gitleaks gardé (betterleaks pas plus rapide ou n'attrape pas le faux jeton)" >> "$O"; fi; }

prefect & passerelle & portable & mesure & ootto & connecteur & wait
for f in prefect agentgateway portable mesure ootto connecteur; do echo "== $f ==" >> "$E/resume_lot7.txt"; cat "$E/lot7_$f.txt" >> "$E/resume_lot7.txt" 2>/dev/null; done
echo "lot 7 fini $(date -u +%FT%TZ)" >> "$E/resume_lot7.txt"
clear 2>/dev/null; echo "===== LOT 7 (copie tout ce qui est entre les deux barres) ====="
grep -vE '^réglages' "$E/lot7_prefect.txt" | cut -c1-200
grep -vE '^$' "$E/lot7_agentgateway.txt" | cut -c1-200
cut -c1-200 "$E/lot7_ootto.txt" "$E/lot7_connecteur.txt"
cut -c1-200 "$E/lot7_portable.txt"
head -8 "$E/lot7_mesure.txt" | cut -c1-150
echo "====="
