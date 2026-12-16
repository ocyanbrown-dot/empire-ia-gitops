# Lot 6 (16/12, décisions d'Ocyan 01:25) : une commande, chantiers en parallèle, résumé à l'écran.
#  A. Connecteur de lecture : le lot 5 n'a trouvé aucun délai à changer (« RIEN »). Ce lot cherche le délai sous toutes
#     ses formes (timeout=, asyncio.wait_for(x, N), variable d'environnement, constante), le porte à 60 s, GARDE le scan,
#     mesure le temps réel d'un scan gitleaks sur un fichier, relance l'unité (unité utilisateur : pas de sudo) et fait
#     une vraie lecture. L'extrait du code autour du refus s'affiche, secrets masqués, pour la correction de fond.
#  B. agentgateway remplace LiteLLM (Ocyan 16/12 00:04) : la seule différence du lot 5 était le nom « glm-* », qui n'est
#     pas un modèle mais un motif (appelé tel quel, il est refusé en amont). Essai refait sans les noms à motif,
#     même règle : bascule seulement si tout répond pareil, retour automatique sinon.
#  C. Portable : essai SSH par le maillage (100.64.0.3), puis rôle portable_windows : Nomad client, secteur seulement.
#  D. Ootto-AI : copie des dépôts publics sous licence MIT seulement (Ocyan 01:25), compétences reliées à Hermes
#     sous le préfixe ootto-. Les dépôts sans licence ne sont pas copiés.
#  E. Outils officiels (TruffleHog, restic, Litestream ; Scrapling sur la tour) : rôle outils_utilisateur, sans sudo.
#  F. Mesures pour le lot 7 (services lourds sur la tour, Onyx, OpenBao, zéro perte). Lecture seule.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E"
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
echo "lot 6 lancé $(date -u +%FT%TZ)" > "$E/resume_lot6.txt"
# recherches grep laissées en marche par le lot 5 (plus de 10 minutes)
for p in $(pgrep -u "$USER" -f '^grep -rlI'); do [ "$(ps -o etimes= -p "$p" | tr -d ' ')" -gt 600 ] 2>/dev/null && kill "$p"; done

# ---------- A ----------
connecteur() { local O="$E/lot6_connecteur.txt"; : > "$O"
  local P F U GL; P=$(ss -ltnpH 'sport = :8765' 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1)
  F=~/empire-ia/vole/mcp-duet/composite.py; [ -f "$F" ] || F=$(grep -rlI --include='*.py' --exclude-dir={_venvs,venv,.venv,node_modules,site-packages,__pycache__} 'scan gitleaks hors delai' ~/empire-ia ~/duet 2>/dev/null | head -1)
  echo "processus ${P:-aucun} ; fichier : ${F:-introuvable}" >> "$O"; [ -f "$F" ] || return
  cp -p "$F" "$F.avant-lot6" 2>>"$O" || { echo "ÉCHEC : copie impossible" >> "$O"; return; }
  python3 - "$F" >> "$O" 2>&1 <<'PY'
import re, sys
p = sys.argv[1]; L = open(p).read().split("\n")
i = next((k for k, l in enumerate(L) if "scan gitleaks hors delai" in l), None)
if i is None:
    print("changé : RIEN (phrase du refus introuvable)"); sys.exit()
lo, fait, noms = max(0, i - 45), [], set()
def bas(v):
    try: return float(v) < 60
    except ValueError: return False
for k in range(lo, i + 1):
    l = L[k]
    m = re.search(r"timeout\s*=\s*([0-9.]+)", l)
    if m and bas(m.group(1)):
        l = l[:m.start(1)] + "60" + l[m.end(1):]; fait.append(f"ligne {k+1} timeout {m.group(1)} -> 60")
    m = re.search(r"wait_for\(.*,\s*([0-9.]+)\s*\)", l)
    if m and bas(m.group(1)):
        l = l[:m.start(1)] + "60" + l[m.end(1):]; fait.append(f"ligne {k+1} wait_for {m.group(1)} -> 60")
    for m in re.finditer(r"(?:timeout\s*=\s*|wait_for\(.*,\s*)([A-Za-z_][A-Za-z0-9_.]*)", l): noms.add(m.group(1).split(".")[-1])
    L[k] = l
for k, l in enumerate(L):
    m = re.search(r"(?:os\.environ\.get|os\.getenv)\(\s*['\"]([A-Z0-9_]*(?:TIMEOUT|DELAI|DELAY)[A-Z0-9_]*)['\"]\s*,\s*['\"]?([0-9.]+)", l, re.I)
    if m and bas(m.group(2)):
        L[k] = l[:m.start(2)] + "60" + l[m.end(2):]; fait.append(f"ligne {k+1} défaut de {m.group(1)} {m.group(2)} -> 60"); l = L[k]
    m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?::\s*\w+\s*)?=\s*([0-9.]+)\s*(#.*)?$", l)
    if m and (m.group(1) in noms or re.search(r"timeout|delai|delay", m.group(1), re.I)) and bas(m.group(2)):
        L[k] = l[:m.start(2)] + "60" + l[m.end(2):]; fait.append(f"ligne {k+1} {m.group(1)} {m.group(2)} -> 60")
open(p, "w").write("\n".join(L))
print("changé :", "; ".join(fait) if fait else "RIEN (aucun délai chiffré trouvé, voir l'extrait)")
print("== extrait autour du refus ==")
for k in range(max(0, i - 28), min(len(L), i + 3)): print(f"{k+1:4} {L[k][:140]}")
print("== lignes qui parlent de gitleaks ou de délai ==")
for k, l in enumerate(L):
    if re.search(r"gitleaks|TIMEOUT|DELAI", l) and not (i - 28 <= k <= i + 2): print(f"{k+1:4} {l.strip()[:140]}")
PY
  python3 -m py_compile "$F" 2>>"$O" || { cp -p "$F.avant-lot6" "$F"; echo "ÉCHEC : fichier invalide, copie remise" >> "$O"; return; }
  GL=$(command -v gitleaks || ls ~/.local/bin/gitleaks 2>/dev/null); local T0 T1
  if [ -n "$GL" ]; then T0=$(date +%s.%N); timeout 120 "$GL" dir --no-banner "$E/resume_lot2.txt" >/dev/null 2>&1 || timeout 120 "$GL" detect --no-git --no-banner --source "$E/resume_lot2.txt" >/dev/null 2>&1
    T1=$(date +%s.%N); echo "scan gitleaks d'un fichier : $(awk -v a=$T0 -v b=$T1 'BEGIN{printf "%.1f s", b-a}') ($($GL version 2>/dev/null))" >> "$O"; else echo "scan gitleaks : binaire introuvable dans le PATH" >> "$O"; fi
  echo "charge du VPS : $(cut -d' ' -f1-3 /proc/loadavg)" >> "$O"
  systemctl --user cat mcp-duet.service 2>/dev/null | grep -iE '^(Environment|CPUQuota|Nice|ExecStart)' | masque | sed 's/^/unité : /' >> "$O"
  systemctl --user restart mcp-duet.service >> "$O" 2>&1; local n=0; until ss -ltnH 'sport = :8765' | grep -q . || [ $n -ge 30 ]; do sleep 1; n=$((n+1)); done; sleep 2
  local H B S2 R; H=$(mktemp); B='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"lot6","version":"1"}}}'
  local hd=(-H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream')
  curl -s -m 20 -D "$H" "${hd[@]}" -d "$B" http://127.0.0.1:8765/mcp >/dev/null
  S2=$(grep -i '^mcp-session-id' "$H" | awk '{print $2}' | tr -d '\r'); [ -n "$S2" ] && hd+=(-H "mcp-session-id: $S2")
  curl -s -m 10 "${hd[@]}" -d '{"jsonrpc":"2.0","method":"notifications/initialized"}' http://127.0.0.1:8765/mcp >/dev/null
  T0=$(date +%s.%N); R=$(curl -s -m 90 "${hd[@]}" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"read_text_file","arguments":{"path":"'"$HOME"'/empire-ia/etat/resume_lot2.txt"}}}' http://127.0.0.1:8765/mcp); T1=$(date +%s.%N)
  echo "lecture après correction ($(awk -v a=$T0 -v b=$T1 'BEGIN{printf "%.1f s", b-a}'), session ${S2:+oui}${S2:-NON}) : $(tr '\n' ' ' <<<"$R" | masque | cut -c1-260)" >> "$O"
  journalctl --user -u mcp-duet.service --since '-3 min' --no-pager 2>/dev/null | grep -iE 'error|exception|gitleaks|refus|timeout' | tail -6 | masque | cut -c1-200 | sed 's/^/journal : /' >> "$O"; rm -f "$H"; }

# ---------- B ----------
passerelle() { local O="$E/lot6_agentgateway.txt" V=v1.8.1 B=~/.local/bin/agentgateway C=~/.config/agentgateway; : > "$O"
  [ -x "$B" ] && [ -f "$C/config_essai.yaml" ] && [ -f "$C/env" ] || { echo "ÉCHEC : fichiers du lot 4 absents" >> "$O"; return; }
  local P U PORTEE NOMS N1; P=$(ss -ltnpH 'sport = :5798' | grep -oP 'pid=\K[0-9]+' | head -1)
  U=$(systemctl --user status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); PORTEE=user; [ -z "$U" ] && PORTEE=autre
  case "$U" in agentgateway*) echo "DÉJÀ BASCULÉ : agentgateway répond sur 5798" >> "$O"; return;; esac
  echo "LiteLLM : pid $P, unité ${U:-?} ($PORTEE)" >> "$O"
  NOMS=$(tr ' ' '\n' < "$C/noms" | grep -v '\*' | grep . | paste -sd' '); N1=${NOMS%% *}
  echo "noms à motif mis de côté (pas des modèles) : $(tr ' ' '\n' < "$C/noms" | grep '\*' | paste -sd' ')" >> "$O"
  local APS; APS=$( { grep -rhoI -iE "x-porte-appelant['\": ]+[a-z0-9_.-]+" ~/.hermes/config.yaml ~/empire-ia/vole ~/empire-ia/litellm-glm ~/.config/systemd/user 2>/dev/null | grep -oE "[a-z0-9_.-]+$"; echo tos_production; } | grep -vi appelant | sort -u | head -8 | paste -sd' ')
  systemd-run --user --unit=agentgateway-essai6 --collect -p EnvironmentFile="$C/env" "$B" -f "$C/config_essai.yaml" >/dev/null 2>&1; sleep 6
  local CLE; CLE=$(grep -E '^LITELLM_MASTER_KEY=' "$C/env" | cut -d= -f2-); local DIFF="" OKL=0 OKA=0
  q() { echo '{"model":"'"$1"'","messages":[{"role":"user","content":"Réponds seulement : ok"}],"max_tokens":5}'; }
  essai() { local port=$1 m=$2 a=$3 k=$4; curl -s -o /dev/null -w '%{http_code}' -m 90 "127.0.0.1:$port/v1/chat/completions" -H 'content-type: application/json' ${k:+-H "Authorization: Bearer $k"} ${a:+-H "X-Porte-Appelant: $a"} -d "$(q "$m")"; }
  echo "== chaque modèle avec tos_production : nom | LiteLLM | agentgateway ==" >> "$O"
  for n in $NOMS; do local l a; l=$(essai 5798 "$n" tos_production "$CLE"); a=$(essai 15798 "$n" tos_production)
    echo "  $n | $l | $a" >> "$O"; [ "$l" = 200 ] && OKL=$((OKL+1)); [ "$a" = 200 ] && OKA=$((OKA+1)); [ "$l" != "$a" ] && DIFF="$DIFF $n"; done
  echo "== chaque appelant sur $N1 : appelant | LiteLLM | agentgateway ==" >> "$O"
  for ap in "" inconnu_lot6 $APS; do local l a; l=$(essai 5798 "$N1" "$ap" "$CLE"); a=$(essai 15798 "$N1" "$ap")
    echo "  ${ap:-(aucun)} | $l | $a" >> "$O"; [ "$l" != "$a" ] && DIFF="$DIFF appelant:${ap:-aucun}"; done
  systemctl --user stop agentgateway-essai6 2>/dev/null
  if [ -n "$DIFF" ] || [ "$PORTEE" != user ] || [ "$OKL" = 0 ]; then
    echo "PAS DE BASCULE : différences [${DIFF# }] ; LiteLLM $PORTEE ; OK LiteLLM $OKL / agentgateway $OKA" >> "$O"; return; fi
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
  local KO=""; for n in $NOMS; do local avant; avant=$(grep -E "^  $n \| " "$O" | head -1 | awk -F' \\| ' '{print $2}')
    [ "$(essai 5798 "$n" tos_production)" = "$avant" ] || KO="$KO $n"; done
  echo "après bascule : noms qui ne répondent plus comme avant [${KO# }]" >> "$O"
  if [ -n "$KO" ]; then echo "RETOUR AUTOMATIQUE à LiteLLM" >> "$O"; bash <(git -C "$G" show origin/main:amorcage/retour_litellm.sh) >> "$O" 2>&1; return; fi
  echo "BASCULE FAITE $(date -u +%T) : agentgateway sur 5798, LiteLLM arrêté et désactivé (fichiers gardés)" >> "$O"
  for c in $(docker ps --format '{{.Names}}' 2>/dev/null | grep -iE 'redis-cache'); do docker update --restart=no "$c" >/dev/null; docker stop "$c" >/dev/null; echo "Redis $c arrêté (données gardées)" >> "$O"; done
  echo "mémoire : agentgateway $(ps -o rss= -C agentgateway | awk '{s+=$1} END {printf "%d Mo", s/1024}') (LiteLLM prenait 116 Mo)" >> "$O"
  grep -lE 'litellm-glm|systemctl.*litellm' ~/empire-ia/vole/*.py ~/empire-ia/*.py 2>/dev/null | sed 's/^/à adapter (redémarre LiteLLM) : /' >> "$O"; }

# ---------- C ----------
portable() { local O="$E/lot6_portable.txt"; : > "$O"
  local K=~/.ssh/empire_portable R
  R=$(ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=12 -o StrictHostKeyChecking=accept-new ocyan@100.64.0.3 hostname 2>&1 | tr -d '\r' | tail -1)
  echo "SSH vers le portable : $R" >> "$O"
  ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=12 ocyan@100.64.0.3 'whoami' >/dev/null 2>&1 || { echo "ÉCHEC SSH : Nomad pas installé sur le portable" >> "$O"; return; }
  echo "secteur : $(ssh -i "$K" -o BatchMode=yes ocyan@100.64.0.3 'powershell -NoProfile -Command "(Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus -ErrorAction SilentlyContinue).PowerOnline"' 2>/dev/null | tr -d '\r' | head -1)" >> "$O"
  ( cd "$G" && ~/.local/bin/ansible-galaxy collection install -r requirements.yml >/dev/null 2>&1
    ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags portable 2>&1 ) > "$E/lot6_portable_ansible.log"
  grep -E '^portable +:' "$E/lot6_portable_ansible.log" | sed 's/^/Ansible /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot6_portable_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"
  sleep 20; echo "== appareils Nomad ==" >> "$O"; nomad node status -address=http://100.64.0.2:4646 2>&1 | head -6 >> "$O"; }

# ---------- D ----------
ootto() { local O="$E/lot6_ootto.txt" D=~/empire-ia/vole/ootto-ai S=~/.hermes/skills; : > "$O"; mkdir -p "$D"
  local r n=0 lien=0
  for r in claude-content-skills claude-virality-skill claude-figma-stack ootto-watch claude-reporting-skills claude-support-skills \
           claude-scheduling-skills claude-lead-skills claude-inbox-skills claude-invoice-skills claude-watch claude-instagram-autopilot; do
    [ -d "$D/$r/.git" ] || git clone -q --depth 1 "https://github.com/Ootto-AI/$r.git" "$D/$r" 2>/dev/null || { echo "  $r : copie impossible" >> "$O"; continue; }
    local Lc; Lc=$(cat "$D/$r"/LICENSE* "$D/$r"/LICENCE* 2>/dev/null | head -3 | tr '\n' ' ')
    if ! grep -qi 'MIT License\|Permission is hereby granted, free of charge' "$D/$r"/LICENSE* 2>/dev/null; then
      echo "  $r : PAS MIT (${Lc:0:60}), gardé à part, pas relié à Hermes" >> "$O"; continue; fi
    n=$((n+1))
    while IFS= read -r f; do local d nom; d=$(dirname "$f"); nom="ootto-$(basename "$d")"; [ "$d" = "$D/$r" ] && nom="ootto-$r"
      [ -e "$S/$nom" ] || { ln -s "$d" "$S/$nom" && lien=$((lien+1)); }; done < <(find "$D/$r" -name SKILL.md -not -path '*/.git/*')
    echo "  $r : MIT, $(find "$D/$r" -name SKILL.md -not -path '*/.git/*' | wc -l) compétences" >> "$O"; done
  echo "OOTTO : $n dépôts MIT copiés, $lien compétences reliées à Hermes (préfixe ootto-)" >> "$O"
  # rea-unlimited (version d'Ocyan de morluto/rea, déjà dans Hermes) : ce qui diffère de l'original, pour le relier en réflexe
  local R=$S/rea-unlimited; { echo "== rea-unlimited : différences avec SKILL.orig.md =="; diff "$R/SKILL.orig.md" "$R/SKILL.md" 2>&1 | head -80
    echo "== rea installé ? =="; command -v rea; ls ~/.hermes/mcp* 2>/dev/null; grep -n -i -A3 'rea' ~/.hermes/config.yaml 2>/dev/null | head -12; } | masque > "$E/lot6_rea.txt"; }

# ---------- E ----------
outils() { ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps,tour --tags outils 2>&1 ) > "$E/lot6_outils.log"
  { grep -E '^(vps|tour) +:' "$E/lot6_outils.log" | sed 's/^/outils /'; grep -E 'python3-venv manque|^fatal' "$E/lot6_outils.log" | head -3 | cut -c1-200
    echo "TruffleHog $(~/.local/bin/trufflehog --version 2>&1 | grep -oE '[0-9.]+' | head -1), restic $(~/.local/bin/restic version 2>/dev/null | awk '{print $2}'), Litestream $(~/.local/bin/litestream version 2>/dev/null)"; } > "$E/lot6_outils.txt"; }

# ---------- F ----------
mesures() { local O="$E/lot6_mesures.txt"; : > "$O"
  echo "== tour ==" >> "$O"; ssh -o BatchMode=yes -o ConnectTimeout=10 tour 'echo "processeurs $(nproc) ; $(free -m | awk "/^Mem/{print \"mémoire libre \" \$7 \" Mo sur \" \$2}") ; disque libre $(df -h / | awk "NR==2{print \$4}") ; charge $(cut -d" " -f1-3 /proc/loadavg)"; docker ps --format "  conteneur {{.Names}} {{.Image}}" 2>/dev/null | head -15; command -v docker >/dev/null && echo "  docker : oui" || echo "  docker : NON"' >> "$O" 2>&1
  echo "== VPS ==" >> "$O"; echo "processeurs $(nproc) ; $(free -m | awk '/^Mem/{print "mémoire libre " $7 " Mo sur " $2}') ; disque libre $(df -h / | awk 'NR==2{print $4}')" >> "$O"
  docker stats --no-stream --format '  {{.Name}} | {{.CPUPerc}} | {{.MemUsage}}' 2>/dev/null | sort -t'|' -k2 -rn | head -15 >> "$O"
  echo "== bases Postgres (pour pgBackRest) ==" >> "$O"; docker ps --format '{{.Names}} {{.Image}} {{.Mounts}}' 2>/dev/null | grep -i -E 'postgres|pgvector|timescale' | cut -c1-200 >> "$O"
  echo "== bases SQLite (pour Litestream) ==" >> "$O"; find ~/empire-ia ~/.hermes ~/duet -name '*.db' -size +100k -not -path '*/node_modules/*' 2>/dev/null | head -12 | while read -r f; do echo "  $f $(du -h "$f" | cut -f1)"; done >> "$O"
  echo "== NATS ==" >> "$O"; { pgrep -a nats-server; docker ps --format '{{.Names}} {{.Image}}' | grep -i nats; } 2>/dev/null | cut -c1-200 >> "$O"
  echo "== Prefect (résultats gardés ?) ==" >> "$O"; env | grep -E '^PREFECT_RESULTS' >> "$O"; grep -rhoE 'PREFECT_RESULTS_PERSIST_BY_DEFAULT=\S+' ~/.config/systemd/user 2>/dev/null | head -2 >> "$O"
  echo "== modèles d'embeddings de la passerelle (pour Onyx, pas de LLM sur la tour) ==" >> "$O"
  local CLE; CLE=$(grep -E '^LITELLM_MASTER_KEY=' ~/.config/agentgateway/env 2>/dev/null | cut -d= -f2-)
  curl -s -m 15 127.0.0.1:5798/v1/models ${CLE:+-H "Authorization: Bearer $CLE"} -H 'X-Porte-Appelant: tos_production' | grep -oE '"id": ?"[^"]+"' | cut -d'"' -f4 | paste -sd' ' | sed 's/^/  modèles : /' >> "$O"
  grep -iE 'embed' ~/empire-ia/litellm-glm/*.yaml ~/.config/agentgateway/*.yaml 2>/dev/null | head -4 | masque | sed 's/^/  /' >> "$O"
  echo "== Nomad : serveurs ==" >> "$O"; nomad server members -address=http://100.64.0.2:4646 2>&1 | head -4 >> "$O"
  echo "== onduleur (NUT) ==" >> "$O"; ssh -o BatchMode=yes tour 'command -v upsc && upsc -l 2>&1; lsusb 2>/dev/null | grep -iE "ups|apc|cyber|eaton|power"' >> "$O" 2>&1; }

connecteur & passerelle & portable & ootto & outils & mesures & wait
for f in connecteur agentgateway portable ootto outils mesures rea; do echo "== $f ==" >> "$E/resume_lot6.txt"; cat "$E/lot6_$f.txt" >> "$E/resume_lot6.txt" 2>/dev/null; done
echo "lot 6 fini $(date -u +%FT%TZ)" >> "$E/resume_lot6.txt"
clear 2>/dev/null; echo "===== LOT 6 (copie tout ce qui est entre les deux barres) ====="
grep -vE '^== lignes qui' "$E/lot6_connecteur.txt" | cut -c1-200
grep -E '^(LiteLLM|DÉJÀ|noms à motif|ÉCHEC|PAS DE BASCULE|BASCULE|RETOUR|après bascule|Redis|mémoire|à adapter)|^  \S+ \| ' "$E/lot6_agentgateway.txt" | cut -c1-200
cut -c1-200 "$E/lot6_portable.txt"
grep -E '^OOTTO|PAS MIT|impossible' "$E/lot6_ootto.txt" | cut -c1-160
cut -c1-200 "$E/lot6_outils.txt"
grep -E '^==|processeurs|mémoire|modèles :|docker :' "$E/lot6_mesures.txt" | cut -c1-200
echo "====="
