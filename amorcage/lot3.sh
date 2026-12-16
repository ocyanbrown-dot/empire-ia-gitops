# Lot 3 : pourquoi le connecteur de lecture (Cloudfare MPC, port 8765) répond « Internal server error » à chaque lecture.
# LECTURE SEULE. Rien n'est arrêté, relancé ni changé. Les listes de dossiers marchent, les lectures de fichiers échouent
# depuis environ 18 h 20 (heure de Toronto), juste après le lot 1 (mode appliquer, 18 h 18 à 18 h 25). Le relancer (lot 2) n'a rien réglé.
# Comme le connecteur ne peut pas lire ce fichier, le lot affiche aussi un court résumé à l'écran (secrets masqués).
E=~/empire-ia/etat; O="$E/lot3_connecteur.txt"; : > "$O"
masque() { sed -E 's/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]+/\1…/g; s/((api[_-]?key|token|secret|password|authorization|bearer)["'"'"' :=]+)[^ ,"'"'"']+/\1***/Ig'; }
P=$(ss -ltnpH 'sport = :8765' 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1)
{ echo "== processus sur 8765 : ${P:-aucun} =="
  [ -n "$P" ] && { ps -o pid,etime,rss,cmd -p "$P" | cut -c1-220; echo "dossier : $(readlink /proc/$P/cwd)"; echo "enfants :"; pstree -ap "$P" 2>/dev/null | cut -c1-200 | head -10; }
  U=$(systemctl --user status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service'); [ -z "$U" ] && U=$(systemctl status "$P" 2>/dev/null | head -1 | grep -oE '[A-Za-z0-9@._-]+\.service')
  echo "unité : ${U:-aucune}"
  echo "== erreurs du journal depuis 18 h =="
  { journalctl --user -u "${U:-x}" --since "18:00" --no-pager -o short-iso 2>/dev/null; journalctl -u "${U:-x}" --since "18:00" --no-pager -o short-iso 2>/dev/null; } \
    | grep -iE -A3 'error|traceback|exception|errno|denied|enoent|eacces|killed' | tail -40 | cut -c1-260 | masque
  echo "== essai de lecture en direct sur 127.0.0.1:8765 =="
  H=$(mktemp); B='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"lot3","version":"1"}}}'
  for chemin in /mcp /mcp/; do R=$(curl -s -m 20 -D "$H" -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -d "$B" "http://127.0.0.1:8765$chemin"); [ -n "$R" ] && break; done
  S=$(grep -i '^mcp-session-id' "$H" | awk '{print $2}' | tr -d '\r'); echo "initialisation : $(head -c 200 <<<"$R")"
  hd=(-H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream'); [ -n "$S" ] && hd+=(-H "mcp-session-id: $S")
  curl -s -m 10 "${hd[@]}" -d '{"jsonrpc":"2.0","method":"notifications/initialized"}' "http://127.0.0.1:8765$chemin" >/dev/null
  echo "lecture (resume_lot2.txt) :"; curl -s -m 60 "${hd[@]}" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"read_text_file","arguments":{"path":"'"$HOME"'/empire-ia/etat/resume_lot2.txt"}}}' "http://127.0.0.1:8765$chemin" | head -c 900 | masque; echo
  echo "liste (pour comparer) :"; curl -s -m 60 "${hd[@]}" -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_file_info","arguments":{"path":"'"$HOME"'/empire-ia/etat/resume_lot2.txt"}}}' "http://127.0.0.1:8765$chemin" | head -c 300; echo
  rm -f "$H"
  echo "== ce qui a changé entre 18 h et 18 h 30 près du connecteur =="
  D=$(readlink /proc/${P:-0}/cwd 2>/dev/null); [ -n "$D" ] && find "$D" -maxdepth 4 -newermt "$(date +%F) 18:00" ! -newermt "$(date +%F) 18:40" -type f 2>/dev/null | grep -v -e node_modules/.cache -e __pycache__ | head -20
  find ~/.local/lib ~/.config/systemd/user ~/.npm/_logs -maxdepth 3 -newermt "$(date +%F) 18:00" ! -newermt "$(date +%F) 18:40" 2>/dev/null | head -15
  echo "== lot 1 (mode appliquer) : tâches changées =="; grep -E 'changed:|TASK \[' "$E/ansible-pull.log" "$E/ansible.log" 2>/dev/null | grep -B1 'changed:' | tail -30 | cut -c1-200
  echo "== disque et mémoire =="; df -h ~ /tmp | tail -2; free -m | head -2
} > "$O" 2>&1
echo; echo "===== LOT 3 : connecteur (copie seulement les lignes entre les deux barres) ====="
grep -A12 '== erreurs du journal' "$O" | tail -12; grep -A2 '^lecture (' "$O" | cut -c1-300; grep -A12 'tâches changées' "$O" | tail -10
echo "====="; echo "complet : $O"
