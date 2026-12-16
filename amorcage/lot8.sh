# Lot 8 (16/12, après le lot 7) : une commande, chantiers en parallèle, résumé à l'écran.
#  A. LiteLLM : le lot 7 a montré que son repli sur refus était vide ([]) et qu'agentgateway sert les 14 modèles.
#     1. repli_refus.py passe sur agentgateway (l'original reste : repli_refus.py.avant-agentgateway, et chez Ocyan).
#     2. On cherche tout ce qui dépend encore de LiteLLM (chemin litellm-glm, import litellm).
#     3. Seulement si plus rien n'en dépend ET que le nouveau banc est VERT : copie datée (tar vérifié) puis suppression
#        (Ocyan 16/12 16:25 : « supprime LiteLLM s'il dérange »). Sinon rien n'est supprimé et la liste est affichée.
#  B. rea (original morluto/rea, paquet npm officiel rea-agents 7.1.0) devient un outil MCP normal de Hermes
#     (Ocyan 16/12 16:51 : « il faut l'utiliser systématiquement comme n'importe quel outil »). rea-unlimited n'est pas branché.
#  C. Portable : pourquoi SSH ne passe pas alors que le maillage le voit en ligne (relais DERP ? port 22 fermé ?).
#     Si SSH répond, les réglages d'appareil (veille, Wi-Fi, USB, cartes réseau) puis Nomad client s'installent.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; mkdir -p "$E"
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
echo "lot 8 lancé $(date -u +%FT%TZ)" > "$E/resume_lot8.txt"

# ---------- A ----------
litellm() { local O="$E/lot8_litellm.txt"; : > "$O"
  local V=~/empire-ia/vole/repli_refus.py DEP R TGZ
  [ -f "$V.avant-agentgateway" ] || cp -p "$V" "$V.avant-agentgateway"
  install -m 0755 "$G/amorcage/fichiers/repli_refus.py" "$V"
  R=$(cd ~/empire-ia && timeout 150 python3 "$V" 2>&1 | tail -1 | cut -c1-160); echo "nouveau banc : $R" >> "$O"
  DEP=$(nice -n 19 grep -rIlE --exclude-dir=litellm-glm --exclude-dir=.git --exclude-dir=__pycache__ --exclude-dir='.venv*' \
        --exclude-dir=_venvs --exclude-dir='venv*' --exclude-dir=archive --exclude-dir='sauvegardes*' --exclude-dir='backups*' \
        --exclude-dir='.bak*' --exclude='*.avant*' --exclude='*.bak*' --exclude='*.jsonl' --exclude='*.md' --exclude='*.log' \
        -e 'litellm-glm' -e '^\s*(import|from) litellm' \
        ~/empire-ia ~/.local/bin ~/.config/systemd/user 2>/dev/null | grep -v '/etat/' | head -30)
  echo "dépendent encore de LiteLLM : ${DEP:-aucun}" | tr '\n' ' ' >> "$O"; echo >> "$O"
  if [ -n "$DEP" ] || ! echo "$R" | grep -q '^VERT'; then echo "LITELLM GARDÉ (rien supprimé)" >> "$O"; return; fi
  systemctl --user is-active -q agentgateway || { echo "LITELLM GARDÉ : agentgateway inactif" >> "$O"; return; }
  mkdir -p ~/sauvegardes; TGZ=~/sauvegardes/litellm-glm-$(date +%Y%m%d-%H%M).tar.gz
  tar -czf "$TGZ" -C ~ empire-ia/litellm-glm .config/systemd/user/litellm-glm.service 2>>"$O"
  if ! tar -tzf "$TGZ" 2>/dev/null | grep -q 'litellm-glm/config.yaml'; then echo "LITELLM GARDÉ : copie illisible" >> "$O"; return; fi
  echo "copie datée : $TGZ ($(du -h "$TGZ" | cut -f1))" >> "$O"
  systemctl --user disable --now litellm-glm.service 2>/dev/null
  rm -f -- /home/godadmin/.config/systemd/user/litellm-glm.service
  rm -rf -- /home/godadmin/empire-ia/litellm-glm
  systemctl --user daemon-reload
  echo "LITELLM SUPPRIMÉ $(date +%T) (retour : tar -xzf $TGZ -C ~ puis systemctl --user daemon-reload)" >> "$O"; }

# ---------- B ----------
rea() { local O="$E/lot8_rea.txt"; : > "$O"
  echo "Node.js : $(node --version 2>&1 | head -1)" >> "$O"
  ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps --tags hermes 2>&1 ) > "$E/lot8_rea_ansible.log"
  grep -E 'Node.js :|MCP voulus' "$E/lot8_rea_ansible.log" | tr -s ' "' ' ' | cut -c1-200 >> "$O"
  grep -E '^vps +:' "$E/lot8_rea_ansible.log" | sed 's/^/Ansible /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot8_rea_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"
  grep -q 'rea:' ~/.hermes/config.yaml && echo "rea dans config.yaml : oui" >> "$O" || { echo "rea dans config.yaml : NON" >> "$O"; return; }
  nice -n 19 timeout 600 npx -y rea-agents@7.1.0 --version > /tmp/lot8_rea_$$ 2>&1; echo "téléchargement rea-agents : code $? $(tail -1 /tmp/lot8_rea_$$ | cut -c1-80)" >> "$O"; rm -f /tmp/lot8_rea_$$
  echo "hermes mcp test rea : $(timeout 300 ~/.local/bin/hermes mcp test rea 2>&1 | tail -3 | tr '\n' ' ' | masque | cut -c1-220)" >> "$O"; }

# ---------- C ----------
portable() { local O="$E/lot8_portable.txt"; : > "$O"
  local K=~/.ssh/empire_portable
  echo "maillage : $(tailscale status 2>/dev/null | grep '100.64.0.3' | tr -s ' ' | cut -c1-160)" >> "$O"
  echo "ping maillage (5) :" >> "$O"; timeout 40 tailscale ping -c 5 100.64.0.3 2>&1 | tail -5 | cut -c1-140 >> "$O"
  tailscale status --json 2>/dev/null | python3 -c '
import json,sys
d=json.load(sys.stdin)
for p in (d.get("Peer") or {}).values():
    if "100.64.0.3" in (p.get("TailscaleIPs") or []):
        print("pair : en ligne %s, relais %s, adresse directe %s, dernière poignée %s, OS %s" % (p.get("Online"), p.get("Relay"), p.get("CurAddr") or "aucune", p.get("LastHandshake"), p.get("OS")))
print("relais DERP du VPS : %s" % ((d.get("Self") or {}).get("Relay")))' >> "$O" 2>&1
  for port in 22 3389 445; do timeout 6 bash -c "</dev/tcp/100.64.0.3/$port" 2>/dev/null && echo "port $port : ouvert" >> "$O" || echo "port $port : fermé ou filtré" >> "$O"; done
  ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=12 ocyan@100.64.0.3 'whoami' >/dev/null 2>&1 || { echo "SSH : pas de réponse (réglages et Nomad attendent)" >> "$O"; return; }
  echo "SSH : OK" >> "$O"
  ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags portable 2>&1 ) > "$E/lot8_portable_ansible.log"
  grep -E 'réglé :|absent sur' "$E/lot8_portable_ansible.log" | tr -s ' "' ' ' | cut -c1-160 | head -12 >> "$O"
  grep -E '^portable +:' "$E/lot8_portable_ansible.log" | sed 's/^/Ansible /' >> "$O"
  grep -E '^(fatal|failed):' -A2 "$E/lot8_portable_ansible.log" | head -6 | masque | cut -c1-220 >> "$O"; }

litellm & rea & portable & wait
for f in litellm rea portable; do echo "== $f ==" >> "$E/resume_lot8.txt"; cat "$E/lot8_$f.txt" >> "$E/resume_lot8.txt" 2>/dev/null; done
echo "lot 8 fini $(date -u +%FT%TZ)" >> "$E/resume_lot8.txt"
echo "====="; cat "$E/resume_lot8.txt"; echo "====="
