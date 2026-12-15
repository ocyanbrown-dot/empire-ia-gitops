"""LiteLLM (BerriAI/litellm), étape 7d : transmettre l'en-tête X-Porte-Appelant des programmes appelants jusqu'à la porte 5799.
Réglage officiel : litellm_settings.model_group_settings.forward_client_headers_to_llm_api (liste de noms de modèles).
Seuls les noms qui vont vers la porte (api_base 127.0.0.1:5799) sont listés ; les noms vers l'abonnement Claude ne le sont pas.
Usage : python3 ce_fichier.py config.yaml"""
import sys, yaml
p = sys.argv[1]; texte = open(p, encoding="utf-8").read(); d = yaml.safe_load(texte)
noms = [e["model_name"] for e in d["model_list"] if "5799" in str(e["litellm_params"].get("api_base", ""))]
ls = d.get("litellm_settings") or {}
if "model_group_settings" in ls:
    deja = (ls["model_group_settings"] or {}).get("forward_client_headers_to_llm_api")
    sys.exit(f"model_group_settings existe déjà ({deja}) : rien écrit, à régler à la main")
bloc = ["  model_group_settings:   # 15/12 étape 7d : l'en-tête X-Porte-Appelant des appelants passe jusqu'à la porte",
        "    forward_client_headers_to_llm_api:"] + [f'      - "{n}"' for n in noms]
L = texte.split("\n")
idx = [i for i, l in enumerate(L) if l.rstrip() == "litellm_settings:"]
if idx: L[idx[0] + 1:idx[0] + 1] = bloc
else: L += ["litellm_settings:"] + bloc
nouveau = "\n".join(L); v = yaml.safe_load(nouveau)
assert v["litellm_settings"]["model_group_settings"]["forward_client_headers_to_llm_api"] == noms
assert [e["model_name"] for e in v["model_list"]] == [e["model_name"] for e in d["model_list"]]
open(p, "w", encoding="utf-8").write(nouveau)
print("en-têtes transmis pour :", ", ".join(noms))
