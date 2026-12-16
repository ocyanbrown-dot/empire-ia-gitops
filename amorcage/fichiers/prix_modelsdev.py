#!/usr/bin/env python3
"""Adaptateur (Python seul, sans venv) : prix $/Mtok (entree, sortie) lus dans etat/models_dev.json (models.dev, relu chaque jour
par la minuterie models-dev). Zero appel reseau ici. Remplace prix_litellm.py (lot 9b, fin de LiteLLM).
Usage : python3 prix_modelsdev.py id=fournisseur/modele ...  -> JSON {id: [entree, sortie]}.  Appele par scripts/routeur_modeles.py.
Lot 9b4 : « anthropic/@sonnet » = le Sonnet le plus récent publié chez models.dev (date de sortie), exactement ce que
l'alias « sonnet » de Claude Code lance. Cause du 9b3 : le routeur visait claude-sonnet-4-5 en dur, une version que
models.dev ne liste plus ; haiku et opus passaient par chance. Le modèle retenu pour chaque alias est écrit dans
etat/prix_modelsdev_choix.json (preuve lisible)."""
import json, os, sys
E = os.path.expanduser("~/empire-ia/etat")
try:
    d = json.load(open(E + "/models_dev.json", encoding="utf-8"))
except (OSError, ValueError):
    print("{}"); sys.exit()

def prix(m):
    c = (m or {}).get("cost") or {}
    if isinstance(c.get("input"), (int, float)) and isinstance(c.get("output"), (int, float)):
        return [round(float(c["input"]), 6), round(float(c["output"]), 6)]
    return None

out, choix = {}, {}
for a in sys.argv[1:]:
    mid, _, cle = a.partition("=")
    four, _, nom = cle.partition("/")
    modeles = (d.get(four) or {}).get("models") or {}
    if nom.startswith("@"):   # famille : le plus récent qui a un prix
        fam = nom[1:]
        cands = [(str(m.get("release_date") or ""), k) for k, m in modeles.items()
                 if fam in k.split("-") and prix(m) and not k.endswith("-latest")]
        nom = max(cands)[1] if cands else nom
    elif nom not in modeles:   # id daté chez models.dev (ex. claude-sonnet-4-5-20250929) : la version la plus récente
        dates = sorted(k for k in modeles if k.startswith(nom + "-"))
        nom = dates[-1] if dates else nom
    p = prix(modeles.get(nom))
    if p:
        out[mid] = p
        choix[mid] = four + "/" + nom
try:
    json.dump(choix, open(E + "/prix_modelsdev_choix.json", "w"), indent=1)
except OSError:
    pass
print(json.dumps(out))
