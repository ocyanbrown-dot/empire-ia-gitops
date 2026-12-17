#!/bin/bash
# Géré par GitOps (rôle production_flux). Script de surveillance (--monitor-script) de la tâche Hermes
# « chaine-reel-reparer » : imprime l'état stable des étapes BRANCHÉES de la chaîne. Hermes (le modèle) ne se réveille
# que quand cette sortie change : un muscle seulement au moment clé, jamais à vide.
python3 - "$HOME/empire-ia/etat/flux_reel/dernier.json" <<'PY'
import json, sys, datetime
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    print("CHAÎNE REEL : jamais lancée (etat/flux_reel/dernier.json absent)"); sys.exit(0)
if d.get("jour") != datetime.date.today().isoformat():
    print("CHAÎNE REEL : pas lancée aujourd'hui (dernier passage %s)" % d.get("jour"))
for e in d.get("etapes", []):
    if e.get("statut") != "EN SERVICE" and "pas encore branché" not in (e.get("cause") or ""):
        print("ROUGE reel-%02d-%s : %s" % (e["n"], e["nom"], e.get("cause")))
for n, r in sorted(d.get("ressources", {}).items()):
    if r.get("pool") in ("vps", "tour") and not r.get("en_ligne"):
        print("RESSOURCE %s hors ligne : %s" % (n, r.get("cause")))
PY
