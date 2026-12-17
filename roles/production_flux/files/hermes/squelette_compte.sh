#!/bin/bash
# Géré par GitOps (rôle production_flux). Tâche cron Hermes « squelette-compte », SANS modèle (--no-agent) :
# chaque heure, compte les appels de modèle par jour et la part déjà transformée en code -> ~/empire-ia/etat/squelette.txt.
# Sortie vide = rien à dire (le rapport est dans le fichier, la sonde Gatus « squelette » suit).
python3 "$HOME/empire-ia/prefect/squelette.py" >/dev/null 2>&1 || echo "SQUELETTE : le compte n'a pas pu s'écrire (squelette.py)."
