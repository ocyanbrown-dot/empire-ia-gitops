"""Export complet de Mem0 avec son SDK officiel (mem0ai), sur une COPIE du dossier de données.
Usage : <python du venv mem0> mem0_export.py <copie de mem0_data> <fichier json de sortie>
Lit la même config que vole/mem0_service.py (Qdrant local, collection "ocyan", user "ocyan").
Contre-vérification : compte exact de la collection Qdrant avec qdrant-client (SDK officiel)."""
import json, os, sys
os.environ.update(MEM0_TELEMETRY="False", FASTEMBED_CACHE_PATH="/tmp/fastembed_cache")
D, SORTIE = sys.argv[1], sys.argv[2]
from mem0 import Memory
M = Memory.from_config({
    "embedder": {"provider": "fastembed", "config": {"model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", "embedding_dims": 384}},
    "vector_store": {"provider": "qdrant", "config": {"path": D + "/qdrant", "collection_name": "ocyan", "embedding_model_dims": 384, "on_disk": True}},
    "llm": {"provider": "openai", "config": {"api_key": "inutile-infer-false"}},
    "history_db_path": D + "/histo.db"})
r = M.get_all(filters={"user_id": "ocyan"}, top_k=1000000)
souvenirs = r["results"] if isinstance(r, dict) else r
json.dump(souvenirs, open(SORTIE, "w"), ensure_ascii=False, indent=1, default=str)
qd = M.vector_store.client.count(collection_name="ocyan", exact=True).count
vus = len(json.load(open(D + "/vus.json"))) if os.path.exists(D + "/vus.json") else -1
print(f"mem0 get_all : {len(souvenirs)}")
print(f"qdrant count : {qd}")
print(f"vus.json : {vus}")
