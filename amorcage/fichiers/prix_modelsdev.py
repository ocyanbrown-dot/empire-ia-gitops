#!/usr/bin/env python3
"""Adaptateur (Python seul, sans venv) : prix $/Mtok (entree, sortie) lus dans etat/models_dev.json (models.dev, relu chaque jour
par la minuterie models-dev). Zero appel reseau ici. Remplace prix_litellm.py (lot 9b, fin de LiteLLM).
Usage : python3 prix_modelsdev.py id=fournisseur/modele ...  -> JSON {id: [entree, sortie]}.  Appele par scripts/routeur_modeles.py."""
import json, os, sys
F = os.path.expanduser("~/empire-ia/etat/models_dev.json")
try:
    d = json.load(open(F, encoding="utf-8"))
except (OSError, ValueError):
    print("{}"); sys.exit()
out = {}
for a in sys.argv[1:]:
    mid, _, cle = a.partition("=")
    four, _, nom = cle.partition("/")
    modeles = (d.get(four) or {}).get("models") or {}
    if nom not in modeles:   # id daté chez models.dev (ex. claude-sonnet-4-5-20250929) : la version la plus récente
        dates = sorted(k for k in modeles if k.startswith(nom + "-"))
        nom = dates[-1] if dates else nom
    c = (modeles.get(nom) or {}).get("cost") or {}
    if isinstance(c.get("input"), (int, float)) and isinstance(c.get("output"), (int, float)):
        out[mid] = [round(float(c["input"]), 6), round(float(c["output"]), 6)]
print(json.dumps(out))
