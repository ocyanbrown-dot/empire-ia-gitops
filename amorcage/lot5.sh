# Lot 5 (16/12, suite du lot 4) : une commande, chantiers en parallèle, résumé à l'écran.
#  A. Connecteur de lecture : le scan gitleaks fait à chaque lecture dépasse son délai sur un VPS chargé, et le connecteur
#     refuse alors la lecture (échec fermé, c'est voulu). Correction : délai porté à 60 s, scan GARDÉ. Copie avant changement.
#  B. agentgateway remplace LiteLLM (Ocyan 16/12 00:04) : essai refait AVEC le nom d'appelant (X-Porte-Appelant), puisque
#     sans nom tout est refusé (403). Bascule seulement si agentgateway donne exactement les mêmes réponses que LiteLLM
#     pour chaque nom de modèle et pour chaque appelant essayé (refusés compris). Retour automatique sinon.
#  C. CrewAI et smolagents s'arrêtent (Ocyan 00:04 « si tu es sur à 200% OK » ; preuve lot 4 : Hermes « Task Delegation »
#     activé). Services et conteneurs arrêtés et désactivés, fichiers gardés ; les scripts qui les appellent sont listés, pas touchés.
#  D. Ootto et REA : ce qu'ils produisent vraiment (pour la question des équipes d'agents expertes).
#  E. Nomad après la ligne sudo : appareils inscrits, Autoscaler, et ce qui consomme le processeur du VPS (pour choisir
#     quoi déplacer en premier sur la tour). Lecture seule.
#  F. Portable : la commande PowerShell (administrateur) qui allume le serveur OpenSSH de Windows, écrite avec la clé
#     PUBLIQUE du VPS (une clé publique n'est pas un secret). Rien n'est lancé sur le portable par ce lot.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E"
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
echo "lot 5 lancé $(date -u +%FT%TZ)" > "$E/resume_lot5.txt"

# ---------- A ----------
connecteur() { local O="$E/lot5_connecteur.txt"; : > "$O"
  local P D F U; P=$(ss -ltnpH 'sport = :8765' 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1); D=$(readlink /proc/${P:-0}/cwd 2>/dev/null)
  F=$(grep -rlI --include='*.py' --exclude-dir={_venvs,venv,.venv,node_modules,site-packages,__pycache__} 'scan gitleaks hors delai' $D ~/duet ~/empire-ia ~/.hermes 2>/dev/null | head -1)
  echo "processus ${P:-aucun} ; fichier : ${F:-introuvable}" >> "$O"; [ -z "$F" ] && return
  cp -p "$F" "$F.avant-lot5" 2>>"$O" || { echo "ÉCHEC : copie impossible (fichier à root ?)" >> "$O"; return; }
  python3 - "$F" >> "$O" 2>&1 <<'PY'
import re, sys
p = sys.argv[1]; L = open(p).read().split("\n")
i = next(k for k, l in enumerate(L) if "scan gitleaks hors delai" in l)
noms, fait = set(), []
for k in range(max(0, i - 30), i + 1):
    m = re.search(r"timeout\s*=\s*([0-9.]+)", L[k])
    if m and float(m.group(1)) < 60:
        L[k] = L[k][:m.start(1)] + "60" + L[k][m.end(1):]; fait.append(f"ligne {k+1} : délai {m.group(1)} -> 60")
    m = re.search(r"timeout\s*=\s*([A-Za-z_][A-Za-z0-9_]*)", L[k])
    if m: noms.add(m.group(1))
for n in noms:
    for k, l in enumerate(L):
        m = re.match(rf"\s*{n}\s*=\s*([0-9.]+)\s*(#.*)?$", l)
        if m and float(m.group(1)) < 60:
            L[k] = l[:m.start(1)] + "60" + l[m.end(1):]; fait.append(f"ligne {k+1} : {n} {m.group(1)} -> 60")
open(p, "w").write("\n".join(L))
print("changé :", "; ".join(fait) if fait else "RIEN (délai introuvable, voir l'extrait)")
print("== extrait autour du scan ==")
for k in range(max(0, i - 30), min(len(L), i + 3)): print(f"{k+1:4} {L[k][:150]}")
PY
  python3 -m py_compile "$F" 2>>"$O" || { cp -p "$F.avant-lot5" "$F"; echo "ÉCHEC : fichier invalide, copie remise" >> "$O"; return; }
  U=$(systemctl --user status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); local S=user
  [ -z "$U" ] && { U=$(systemctl status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); S=système; }
  echo "unité : ${U:-aucune} ($S)" >> "$O"
  if [ "$S" = user ] && [ -n "$U" ]; then systemctl --user restart "$U" >> "$O" 2>&1
  elif [ -n "$U" ]; then sudo -n systemctl restart "$U" >> "$O" 2>&1 || echo "RELANCE À FAIRE : sudo systemctl restart $U" >> "$O"
  else echo "RELANCE À FAIRE : pas d'unité trouvée pour le processus $P" >> "$O"; fi
  sleep 8; local H B S2 R; H=$(mktemp); B='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"lot5","version":"1"}}}'
  curl -s -m 20 -D "$H" -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -d "$B" http://127.0.0.1:8765/mcp >/dev/null
  S2=$(grep -i '^mcp-session-id' "$H" | awk '{print $2}' | tr -d '\r'); local hd=(-H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream'); [ -n "$S2" ] && hd+=(-H "mcp-session-id: $S2")
  curl -s -m 10 "${hd[@]}" -d '{"jsonrpc":"2.0","method":"notifications/initialized"}' http://127.0.0.1:8765/mcp >/dev/null
  R=$( { time -p curl -s -m 90 "${hd[@]}" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"read_text_file","arguments":{"path":"'"$HOME"'/empire-ia/etat/resume_lot2.txt"}}}' http://127.0.0.1:8765/mcp | head -c 300; } 2>&1 )
  echo "lecture après correction : $(tr '\n' ' ' <<<"$R" | masque | cut -c1-330)" >> "$O"; rm -f "$H"; }

# ---------- B ----------
passerelle() { local O="$E/lot5_agentgateway.txt" V=v1.8.1 B=~/.local/bin/agentgateway C=~/.config/agentgateway; : > "$O"
  [ -x "$B" ] && [ -f "$C/config_essai.yaml" ] && [ -f "$C/env" ] || { echo "ÉCHEC : fichiers du lot 4 absents" >> "$O"; return; }
  local P CFG U PORTEE; P=$(ss -ltnpH 'sport = :5798' | grep -oP 'pid=\K[0-9]+' | head -1)
  CFG=$(tr '\0' '\n' < /proc/$P/cmdline | grep -A1 -E '^--config$|^-c$' | tail -1); [ -f "$CFG" ] || CFG=$(readlink -f "/proc/$P/cwd")/$CFG
  U=$(systemctl --user status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); PORTEE=user; [ -z "$U" ] && PORTEE=autre
  echo "LiteLLM : pid $P, unité ${U:-?} ($PORTEE)" >> "$O"
  echo "== où vont les modèles (adresses) ==" >> "$O"; grep -oE 'api_base:\s*\S+' "$CFG" | sort | uniq -c | masque >> "$O"
  echo "== qui vérifie le nom d'appelant ==" >> "$O"; grep -rlI -i 'x-porte-appelant' "$(dirname "$CFG")" ~/empire-ia/vole 2>/dev/null | grep -v -e _venvs -e '\.avant' | head -6 | sed 's/^/  /' >> "$O"
  # appelants essayés : aucun nom, un nom inventé, et chaque nom trouvé dans les appels réels
  local APS; APS=$( { grep -rhoI -iE "x-porte-appelant['\": ]+[a-z0-9_.-]+" ~/.hermes/config.yaml ~/empire-ia/vole ~/empire-ia/litellm-glm ~/.config/systemd/user 2>/dev/null | grep -oE "[a-z0-9_.-]+$"; echo tos_production; } | grep -vi appelant | sort -u | head -8 | paste -sd' ')
  echo "appelants trouvés : $APS" >> "$O"
  systemd-run --user --unit=agentgateway-essai5 --collect -p EnvironmentFile="$C/env" "$B" -f "$C/config_essai.yaml" >/dev/null 2>&1; sleep 6
  local CLE; CLE=$(grep -E '^LITELLM_MASTER_KEY=' "$C/env" | cut -d= -f2-); local DIFF="" OKL=0 OKA=0 N1; N1=$(awk '{print $1}' "$C/noms")
  q() { echo '{"model":"'"$1"'","messages":[{"role":"user","content":"Réponds seulement : ok"}],"max_tokens":5}'; }
  essai() { local port=$1 m=$2 a=$3 k=$4; curl -s -o /dev/null -w '%{http_code}' -m 90 "127.0.0.1:$port/v1/chat/completions" -H 'content-type: application/json' ${k:+-H "Authorization: Bearer $k"} ${a:+-H "X-Porte-Appelant: $a"} -d "$(q "$m")"; }
  echo "== chaque modèle avec tos_production : nom | LiteLLM | agentgateway ==" >> "$O"
  for n in $(cat "$C/noms"); do local l a; l=$(essai 5798 "$n" tos_production "$CLE"); a=$(essai 15798 "$n" tos_production)
    echo "  $n | $l | $a" >> "$O"; [ "$l" = 200 ] && OKL=$((OKL+1)); [ "$a" = 200 ] && OKA=$((OKA+1)); [ "$l" != "$a" ] && DIFF="$DIFF $n"; done
  echo "== chaque appelant sur $N1 : appelant | LiteLLM | agentgateway ==" >> "$O"
  for ap in "" inconnu_lot5 $APS; do local l a; l=$(essai 5798 "$N1" "$ap" "$CLE"); a=$(essai 15798 "$N1" "$ap")
    echo "  ${ap:-(aucun)} | $l | $a" >> "$O"; [ "$l" != "$a" ] && DIFF="$DIFF appelant:${ap:-aucun}"; done
  systemctl --user stop agentgateway-essai5 2>/dev/null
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
  local KO=""; for n in $(cat "$C/noms"); do local avant; avant=$(grep -E "^  $n \| " "$O" | head -1 | awk -F' \\| ' '{print $2}')
    [ "$(essai 5798 "$n" tos_production)" = "$avant" ] || KO="$KO $n"; done
  echo "après bascule : noms qui ne répondent plus comme avant [${KO# }]" >> "$O"
  if [ -n "$KO" ]; then echo "RETOUR AUTOMATIQUE à LiteLLM" >> "$O"; bash <(git -C "$G" show origin/main:amorcage/retour_litellm.sh) >> "$O" 2>&1; return; fi
  echo "BASCULE FAITE $(date -u +%T) : agentgateway sur 5798, LiteLLM arrêté et désactivé (fichiers gardés)" >> "$O"
  for c in $(docker ps --format '{{.Names}}' 2>/dev/null | grep -iE 'redis-cache'); do docker update --restart=no "$c" >/dev/null; docker stop "$c" >/dev/null; echo "Redis $c arrêté (données gardées)" >> "$O"; done
  echo "mémoire : agentgateway $(ps -o rss= -C agentgateway | awk '{s+=$1} END {printf "%d Mo", s/1024}') (LiteLLM prenait 116 Mo)" >> "$O"
  grep -lE 'litellm-glm|systemctl.*litellm' ~/empire-ia/vole/*.py ~/empire-ia/*.py 2>/dev/null | sed 's/^/à adapter (redémarre LiteLLM) : /' >> "$O"; }

# ---------- C ----------
retirer() { local O="$E/lot5_retraits.txt"; : > "$O"
  for m in crewai smolagents; do echo "== $m ==" >> "$O"
    systemctl --user list-unit-files --no-legend 2>/dev/null | awk '{print $1}' | grep -i "$m" | while read -r u; do
      systemctl --user disable --now "$u" >> "$O" 2>&1; echo "  [user] $u : $(systemctl --user is-active "$u")" >> "$O"; done
    systemctl list-unit-files --no-legend 2>/dev/null | awk '{print $1}' | grep -i "$m" | sed 's/^/  [système, pas touché] /' >> "$O"
    docker ps -a --format '{{.Names}}' 2>/dev/null | grep -i "$m" | while read -r c; do
      docker update --restart=no "$c" >/dev/null 2>&1; docker stop "$c" >/dev/null 2>&1; echo "  [conteneur] $c : $(docker inspect -f '{{.State.Status}}' "$c")" >> "$O"; done
    pgrep -af "$m" | grep -v -e pgrep -e lot5 | cut -c1-160 | sed 's/^/  encore en marche : /' >> "$O"
    echo "  qui l'appelle (pas touché) :" >> "$O"; { grep -rlI --exclude-dir={.git,node_modules,_venvs,venv,.venv,__pycache__,bak} -i "$m" ~/empire-ia/vole ~/.config/systemd/user 2>/dev/null; crontab -l 2>/dev/null | grep -i "$m"; } | head -8 | sed 's/^/    /' >> "$O"; done
  local A; A=$(find ~/empire-ia -maxdepth 3 -name 'agent_crewai.py' 2>/dev/null | head -1); [ -n "$A" ] && { echo "== $A (début) ==" >> "$O"; head -25 "$A" | masque >> "$O"; }; }

# ---------- D ----------
ootto_rea() { local O="$E/lot5_ootto_rea.txt"; : > "$O"; local D=~/empire-ia/etat/ootto_ugc_bak
  echo "== ootto : agents ==" >> "$O"; for f in "$D"/agents/*.md; do [ -f "$f" ] && echo "  $(basename "$f") : $(wc -w < "$f") mots ; $(grep -m1 -vE '^\s*(#|$|---)' "$f" | cut -c1-140)" >> "$O"; done
  echo "== ootto : base ottoo.db ==" >> "$O"; python3 - "$D/ottoo.db" >> "$O" 2>&1 <<'PY'
import sqlite3, sys
c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
for (t,) in c.execute("select name from sqlite_master where type='table'"):
    print(f"  {t} : {c.execute(f'select count(*) from \"{t}\"').fetchone()[0]} lignes")
PY
  echo "== ootto : digest (début) ==" >> "$O"; head -20 ~/empire-ia/etat/ootto_digest.txt 2>/dev/null | cut -c1-160 | masque >> "$O"
  echo "== qui lance ootto et rea ==" >> "$O"; { systemctl --user list-timers --all --no-legend 2>/dev/null | grep -iE 'ootto|otto|rea'; crontab -l 2>/dev/null | grep -iE 'ootto|rea_'; } | cut -c1-160 >> "$O"
  echo "== rea_hebdo.py (début) ==" >> "$O"; head -20 ~/empire-ia/rea/rea_hebdo.py 2>/dev/null | masque >> "$O"
  echo "== dernières sorties rea ==" >> "$O"; ls -lt ~/empire-ia/rea ~/empire-ia/etat 2>/dev/null | grep -i rea | head -5 >> "$O"; }

# ---------- E ----------
eau() { local O="$E/lot5_eau.txt"; : > "$O"; local A=http://100.64.0.2:4646
  echo "version Nomad : $(nomad version 2>&1 | head -1)" >> "$O"; echo "== appareils inscrits dans Nomad ==" >> "$O"; nomad node status -address=$A 2>&1 | head -8 >> "$O"
  echo "== travaux ==" >> "$O"; nomad job status -address=$A 2>&1 | head -8 >> "$O"
  echo "== Autoscaler ==" >> "$O"; nomad job status -address=$A autoscaler 2>&1 | tail -4 >> "$O"
  echo "== réglages actifs du placement ==" >> "$O"; nomad operator scheduler get-config -address=$A 2>&1 | head -12 >> "$O"
  echo "== ce qui consomme le VPS (moyenne sur 30 s) ==" >> "$O"
  { ps -eo pid=,comm= ; } > /tmp/lot5_ps.$$; local t1; t1=$(awk '{print $14+$15}' /proc/[0-9]*/stat 2>/dev/null | wc -l); sleep 0
  top -b -d 30 -n 2 -o %CPU 2>/dev/null | awk '/^top -/{n++} n==2' | sed -n '7,20p' | awk '{printf "  %-7s %-6s %-6s %s\n",$1,$9,$10,$12}' >> "$O"
  docker stats --no-stream --format '  conteneur {{.Name}} : {{.CPUPerc}} processeur, {{.MemUsage}}' 2>/dev/null | sort -t: -k2 -rn | head -10 >> "$O"; rm -f /tmp/lot5_ps.$$; }

# ---------- F ----------
portable() { local O="$E/lot5_portable_powershell.txt" K; K=$(cat ~/.ssh/id_ed25519.pub 2>/dev/null || cat ~/.ssh/id_rsa.pub 2>/dev/null)
  [ -z "$K" ] && { echo "ÉCHEC : pas de clé publique dans ~/.ssh" > "$O"; return; }
  cat > "$O" <<PS
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0; Set-Service sshd -StartupType Automatic; Start-Service sshd; Disable-NetFirewallRule -Name OpenSSH-Server-In-TCP -ErrorAction SilentlyContinue; New-NetFirewallRule -Name empire-ssh-maillage -DisplayName 'OpenSSH (maillage Empire seulement)' -Protocol TCP -LocalPort 22 -RemoteAddress 100.64.0.0/10 -Action Allow; Add-Content -Path "\$env:ProgramData\ssh\administrators_authorized_keys" -Value '$K'; icacls "\$env:ProgramData\ssh\administrators_authorized_keys" /inheritance:r /grant 'Administrators:F' /grant 'SYSTEM:F'; Get-Service sshd
PS
}

connecteur & passerelle & retirer & ootto_rea & eau & portable & wait
for f in connecteur agentgateway retraits ootto_rea eau; do echo "== $f ==" >> "$E/resume_lot5.txt"; cat "$E/lot5_$f.txt" >> "$E/resume_lot5.txt" 2>/dev/null; done
echo "lot 5 fini $(date -u +%FT%TZ)" >> "$E/resume_lot5.txt"
clear 2>/dev/null; echo "===== LOT 5 (copie tout ce qui est entre les deux barres) ====="
grep -E '^(processus|changé|ÉCHEC|unité|RELANCE|lecture après)' "$E/lot5_connecteur.txt" | cut -c1-240
grep -E '^(LiteLLM|appelants|ÉCHEC|PAS DE BASCULE|BASCULE|RETOUR|après bascule|Redis|mémoire|à adapter)|^  \S+ \| ' "$E/lot5_agentgateway.txt" | cut -c1-200
grep -E '^\s+\[|encore en marche' "$E/lot5_retraits.txt" | head -8 | cut -c1-160
sed -n '/appareils inscrits/,/travaux/p' "$E/lot5_eau.txt" | head -6 | cut -c1-160
echo "====="
echo "Pour le portable (PowerShell en administrateur, sur le portable) : la commande est dans $E/lot5_portable_powershell.txt"
