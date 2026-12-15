"""LiteLLM (BerriAI/litellm) : plus aucune cible Ollama (décision d'Ocyan 15/12 21:21, pas de LLM sur la tour).
Les noms appelés par le système (libre-qwen, gratuit, gratuit-qwen) restent, mais pointent vers GLM
(règle d'Ocyan 15/12 08:37 : les appels qwen locaux passent à GLM). Les replis vers ces noms sont retirés
(règle d'Ocyan : aucun repli). Les entrées GLM existantes ne changent pas. Usage : python3 ce_fichier.py config.yaml"""
import re, sys, yaml
p = sys.argv[1]; L = open(p, encoding="utf-8").read().split("\n")
GLM = ['      model: "openai/glm-5-3-flash-uncensored"{m}',
       '      api_base: "http://127.0.0.1:5799/ghost/v1"',
       '      api_key: "porte-factice"',
       '      timeout: 25',
       '      max_tokens: 8192']
out, i, cibles = [], 0, {"libre-qwen", "gratuit", "gratuit-qwen"}
while i < len(L):
    l = L[i]; m = re.match(r'  - model_name: "([^"]+)"', l)
    if m and m.group(1) in cibles and i + 2 < len(L) and "ollama" in L[i + 2]:
        out += [l + "   # 15/12 : vers GLM (plus de LLM sur la tour)", L[i + 1]]
        marque = "   # GRATUIT-CIBLE" if "GRATUIT-CIBLE" in L[i + 2] else ""
        out += [g.format(m=marque) for g in GLM]
        i += 2
        while i < len(L) and L[i].startswith("      "): i += 1
        continue
    out.append(l); i += 1
# replis : enlever toute ligne de repli qui vise un nom qwen, puis vider proprement une liste devenue vide
L, out = out, []
for l in L:
    if re.match(r'\s+- \{.*(qwen).*\}', l): continue
    out.append(l)
L, out = out, []
for k, l in enumerate(L):
    m = re.match(r'^(  (?:fallbacks|content_policy_fallbacks)):\s*$', l)
    if m:
        reste = [x for x in L[k + 1:] if x.strip() and not x.strip().startswith("#")]
        if not reste or not reste[0].startswith("    - "):
            l = m.group(1) + ": []   # 15/12 : replis qwen retirés (aucun repli, règle d'Ocyan)"
    out.append(l)
texte = "\n".join(out)
d = yaml.safe_load(texte)
modeles = [e["litellm_params"]["model"] for e in d["model_list"]]
assert not any("ollama" in x for x in modeles), "il reste une cible ollama"
assert not any("11435" in str(e["litellm_params"].get("api_base", "")) for e in d["model_list"]), "11435 encore visé"
avant = [e["model_name"] for e in yaml.safe_load(open(p, encoding="utf-8"))["model_list"]]
assert [e["model_name"] for e in d["model_list"]] == avant, "noms de modèles changés"
open(p, "w", encoding="utf-8").write(texte)
print("modèles :", ", ".join(f'{e["model_name"]}={e["litellm_params"]["model"]}' for e in d["model_list"]))
print("replis :", d["router_settings"].get("fallbacks"), "| politique :", d["router_settings"].get("content_policy_fallbacks"))
