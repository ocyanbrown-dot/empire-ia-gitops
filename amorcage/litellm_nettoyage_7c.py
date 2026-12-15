"""LiteLLM (BerriAI/litellm), étape 7c : gratuit-gemini pointe vers GLM (Gemini rejeté par Ocyan le 15/12 03:07, GLM prend le relais) ;
les dernières mentions d'Ollama/11435 sont retirées si ce sont des commentaires, sinon arrêt sans rien écrire.
Le nom gratuit-gemini reste pour que ses appelants ne cassent pas. Usage : python3 ce_fichier.py config.yaml"""
import re, sys, yaml
p = sys.argv[1]; L = open(p, encoding="utf-8").read().split("\n")
GLM = ['      model: "openai/glm-5-3-flash-uncensored"', '      api_base: "http://127.0.0.1:5799/ghost/v1"',
       '      api_key: "porte-factice"', '      timeout: 25', '      max_tokens: 8192']
out, i = [], 0
while i < len(L):
    l = L[i]; m = re.match(r'  - model_name: "?([^"\s]+)"?', l)
    if m and m.group(1) == "gratuit-gemini" and i + 2 < len(L) and "gemini/" in L[i + 2]:
        out += [l + "   # 15/12 : vers GLM (Gemini rejeté)", L[i + 1]] + GLM; i += 2
        while i < len(L) and L[i].startswith("      "): i += 1
        continue
    out.append(l); i += 1
final = []
for n, l in enumerate(out, 1):
    if re.search(r"ollama|11435", l, re.I):
        code, _, com = l.partition("#")
        if re.search(r"ollama|11435", code, re.I): sys.exit(f"ligne {n} : ollama/11435 hors commentaire, rien écrit : {l.strip()[:120]}")
        print(f"retiré (commentaire) ligne {n} : {l.strip()[:120]}")
        if not code.strip(): continue
        l = code.rstrip()
    final.append(l)
texte = "\n".join(final); d = yaml.safe_load(texte)
assert not any("gemini" in e["litellm_params"]["model"] for e in d["model_list"]), "il reste une cible gemini"
avant = [e["model_name"] for e in yaml.safe_load(open(p, encoding="utf-8"))["model_list"]]
assert [e["model_name"] for e in d["model_list"]] == avant, "noms de modèles changés"
open(p, "w", encoding="utf-8").write(texte)
print("modèles :", ", ".join(f'{e["model_name"]}={e["litellm_params"]["model"]}' for e in d["model_list"]))
