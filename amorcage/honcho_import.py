"""Import des souvenirs Mem0 dans Honcho avec le SDK officiel honcho-ai (plastic-labs/honcho).
Usage : <python du venv honcho> honcho_import.py <export json>
Espace "empire-ia", pair "Ocyan" (ceux de ~/.hermes/honcho.json), session "import-mem0-20261215".
Chaque souvenir garde sa date (created_at) et sa source dans metadata. Relancer ne duplique rien.
Code de sortie 0 seulement si : nombre dans Honcho == nombre exporté ET tous les textes retrouvés."""
import json, os, random, sys
from honcho import Honcho
conf = json.load(open(os.path.expanduser("~/.hermes/honcho.json")))["hosts"]["hermes"]
cle = conf.get("apiKey") or conf.get("api_key") or os.environ.get("HONCHO_API_KEY")
h = Honcho(api_key=cle, base_url=conf["baseUrl"], workspace_id=conf["workspace"], timeout=60)
pair = h.peer(conf["peerName"])
sess = h.session("import-mem0-20261215")
souvenirs = json.load(open(sys.argv[1]))
n = len(souvenirs)
deja = sess.messages(size=1).total
print(f"exportés : {n} ; déjà dans la session Honcho : {deja}")
if deja == 0:
    msgs = []
    for s in souvenirs:
        meta = {"source": "mem0", "mem0_id": str(s.get("id")), "mem0_user_id": "ocyan",
                "mem0_hash": s.get("hash"), "mem0_updated_at": s.get("updated_at"),
                "mem0_metadata": s.get("metadata"), "importe_le": "2026-12-15", "decision": "Ocyan 15/12 21:24"}
        msgs.append(pair.message(s["memory"], metadata={k: v for k, v in meta.items() if v is not None},
                                 created_at=s.get("created_at")))
    for i in range(0, len(msgs), 50):
        sess.add_messages(msgs[i:i + 50])
    print(f"importés : {len(msgs)}")
elif deja != n:
    print(f"ARRÊT : la session contient déjà {deja} messages, différent de {n}. Rien ajouté.")
    sys.exit(2)
textes, page = [], 1
while True:
    p = sess.messages(page=page, size=100)
    textes += [m.content for m in p.items]
    if page >= (p.pages or 1): break
    page += 1
total = sess.messages(size=1).total
manquants = [s["memory"] for s in souvenirs if s["memory"] not in set(textes)]
print(f"PREUVE nombre : Mem0 {n} / Honcho {total} -> {'ÉGAL' if total == n else 'DIFFÉRENT'}")
print(f"PREUVE contenu : {n - len(manquants)}/{n} textes retrouvés dans Honcho")
for s in random.sample(souvenirs, min(3, n)):
    trouve = sess.search(s["memory"][:200], limit=3)
    ok = any(m.content == s["memory"] for m in trouve)
    print(f"échantillon ({'trouvé par recherche' if ok else 'présent, recherche pas encore indexée'}) : {s['memory'][:120]}")
sys.exit(0 if total == n and not manquants else 3)
