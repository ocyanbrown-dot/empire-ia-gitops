#!/bin/bash
# Géré par GitOps (rôle production_flux). Tâche cron Hermes « chaine-reel-lancer », SANS modèle (--no-agent) :
# Hermes lance la chaîne des Reels (flux Prefect « reel ») chaque jour. Le flux tourne dans sa propre unité systemd
# (rien ne le coupe au bout d'une heure) et s'enregistre au serveur Prefect de la tour. Sortie vide = rien à dire.
P="$(dirname "$(readlink -f "$HOME/.local/bin/prefect")")/python"
U="chaine-reel-$(date +%Y%m%d-%H%M%S)"
if ! systemd-run --user --quiet --collect --unit="$U" --working-directory="$HOME/empire-ia/prefect" \
     -E PREFECT_API_URL=http://127.0.0.1:4200/api -E PREFECT_RESULTS_PERSIST_BY_DEFAULT=true \
     "$P" flux_reel.py --lancer; then
  echo "CHAÎNE REEL : Hermes n'a pas pu lancer le flux (systemd-run, unité $U). Voir : journalctl --user -u $U"
  exit 1
fi
