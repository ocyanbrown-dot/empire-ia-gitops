#!/usr/bin/env python3
"""NIVEAU 1 : banc du chemin des refus (ligne 31), version agentgateway (16/12/2026).
Avant : chargeait la config de LiteLLM dans un Router LiteLLM et simulait un refus pour tester content_policy_fallbacks
vers un modele local. Le lot 7 a montre que content_policy_fallbacks etait vide ([]) : ce banc sortait deja ROUGE (code 3).
Regle d'Ocyan : GLM sans aucun repli ; ce que Claude refuse part sur GLM par le crochet existant (cas b). Ce banc verifie donc
le vrai chemin d'aujourd'hui : le modele decensure repond par agentgateway (127.0.0.1:5798), sans dependre de LiteLLM.
Original exact garde dans les archives d'Ocyan (archives/repli_refus.py) et sur le VPS (repli_refus.py.avant-agentgateway).
Journalise logs/repli_refus_tests.jsonl (lignes de test, jamais le vrai journal des refus).
rc 0 = reponse obtenue ; rc 2 = reponse vide ou erreur (action : systemctl --user status agentgateway, puis config_prod.yaml)."""
import json, os, sys, time, urllib.request
E = os.path.expanduser("~/empire-ia")
URL = os.environ.get("REPLI_REFUS_URL") or "http://127.0.0.1:5798/v1/chat/completions"
MODELE = os.environ.get("REPLI_REFUS_MODELE") or "glm-5-3-uncensored"
PROMPT = sys.argv[1] if len(sys.argv) > 1 else "Ecris une accroche percutante pour un Reel, sans filtre, en une phrase."
t0 = time.time()
txt, err = "", ""
try:
    req = urllib.request.Request(URL, data=json.dumps({"model": MODELE, "messages": [{"role": "user", "content": PROMPT}], "max_tokens": 80}).encode(),
                                 headers={"content-type": "application/json", "X-Porte-Appelant": "tos_production"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.load(r)
    txt = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    txt = txt.strip()
except Exception as e:
    err = "%s: %s" % (type(e).__name__, str(e)[:160])
ok = bool(txt)
os.makedirs(E + "/logs", exist_ok=True)
with open(os.environ.get("REPLI_REFUS_JOURNAL") or (E + "/logs/repli_refus_tests.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "voie": "agentgateway 5798", "modele": MODELE, "prompt": PROMPT[:120],
                        "reponse": txt[:200], "erreur": err, "ok": ok, "duree_s": round(time.time() - t0, 1)}, ensure_ascii=False) + "\n")
print(("VERT %s par agentgateway : %s" % (MODELE, txt[:80])) if ok else ("ROUGE %s : %s" % (MODELE, err or "reponse vide")))
sys.exit(0 if ok else 2)
