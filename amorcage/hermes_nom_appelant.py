"""Hermes (NousResearch/hermes-agent) : le fournisseur ghost (GLM par LiteLLM 5798) se nomme à la porte.
Réglage officiel de Hermes : providers.<nom>.extra_headers (déjà utilisé par ghost-tos). Nom : bascule_quota (cas d du CONTRAT
de la porte : admis seulement quand le drapeau de bascule est actif ; au retour du quota Claude, la porte le refusera).
Usage : python3 ce_fichier.py ~/.hermes/config.yaml"""
import sys, yaml
p = sys.argv[1]; texte = open(p, encoding="utf-8").read(); d = yaml.safe_load(texte)
g = d["providers"]["ghost"]
if (g.get("extra_headers") or {}).get("X-Porte-Appelant"): sys.exit(f"déjà nommé : {g['extra_headers']['X-Porte-Appelant']} (rien écrit)")
L = texte.split("\n"); i = L.index("providers:"); j = L.index("  ghost:", i)
k = j + 1
while k < len(L) and L[k].startswith("    "): k += 1
L[k:k] = ["    extra_headers:   # 15/12 : nom d'appelant pour la porte (cas d, bascule de quota)", "      X-Porte-Appelant: bascule_quota"]
v = yaml.safe_load("\n".join(L))
assert v["providers"]["ghost"]["extra_headers"]["X-Porte-Appelant"] == "bascule_quota"
assert {k2: v2 for k2, v2 in v.items() if k2 != "providers"} == {k2: v2 for k2, v2 in d.items() if k2 != "providers"}
open(p, "w", encoding="utf-8").write("\n".join(L)); print("fournisseur ghost de Hermes : X-Porte-Appelant = bascule_quota")
