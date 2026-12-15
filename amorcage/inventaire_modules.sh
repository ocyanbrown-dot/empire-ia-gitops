# Inventaire des modules depuis l'état réel (lecture seule : rien n'est démarré, arrêté ni modifié).
# Sources officielles : systemd, Docker, Gatus (API), Prefect (CLI), crontab. VPS puis tour.
O=~/empire-ia/etat/inventaire_modules.txt
inventaire() {
  echo "### systemd --user (services et minuteries, tous états)"
  systemctl --user list-units --all --type=service,timer --no-pager --plain --no-legend | awk '{print $1, $3, $4}'
  echo "### systemd --user (installés mais jamais chargés)"
  systemctl --user list-unit-files --type=service,timer --no-pager --no-legend | awk '$2!="static"{print $1, $2}'
  echo "### systemd système (services actifs, hors base Ubuntu)"
  systemctl list-units --type=service --state=running --no-pager --plain --no-legend | awk '{print $1}' | grep -vE '^(systemd-|dbus|cron|ssh|rsyslog|snapd|polkit|udisks|ModemManager|multipathd|getty|serial-getty|user@|unattended|networkd|packagekit|fwupd|irqbalance|qemu-guest|apport|accounts-daemon)'
  echo "### Docker (conteneurs, tous états)"
  docker ps -a --format '{{.Names}} {{.Image}} {{.State}} {{.Status}}' 2>&1 | head -80
  echo "### LLM local (Ollama) : qui écoute sur 11434, service, processus, modèles chargés"
  ss -ltnp 2>/dev/null | grep -E ':11434\b' || echo "rien n'écoute sur 11434"
  systemctl is-active ollama.service 2>/dev/null | sed 's/^/ollama.service (système) : /'
  systemctl --user is-active ollama.service 2>/dev/null | sed 's/^/ollama.service (utilisateur) : /'
  ps -eo pid,user,pcpu,rss,args --sort=-pcpu | grep -iE '[o]llama|[l]lama-server|[l]lama.cpp' | cut -c1-160
  curl -s -m 5 http://127.0.0.1:11434/api/ps 2>/dev/null | cut -c1-300; echo
  echo "### crontab"
  crontab -l 2>/dev/null | grep -v '^#' | grep .
}
{ echo "date: $(date -Is)"
  echo "======== VPS"; inventaire
  echo "### Gatus (toutes les sondes : groupe_nom succès)"
  curl -s 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c 'import json,sys
for e in json.load(sys.stdin):
    r=(e.get("results") or [{}])[-1]
    print(e.get("key"), "VERT" if r.get("success") else "ROUGE")'
  echo "### Prefect (déploiements)"
  timeout 60 ~/.local/bin/prefect deployment ls 2>&1 | grep -E '│' | head -60
  echo "======== TOUR"; ssh -o BatchMode=yes tour "$(declare -f inventaire); inventaire" 2>&1
} > "$O" 2>&1
wc -l "$O"; grep -c ROUGE "$O"
