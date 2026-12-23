## 23/12 16:00Z : session claude-rc, embedder Graphiti rétabli — la base se remplit enfin (FOCUS point 6)

Graphiti (#707) montrait une enveloppe verte mais sa base était VIDE : logique métier morte. Deux blocages prouvés en
direct et corrigés, réversibles :

1. **Porte 403 « appelant inconnu ».** graphiti-mcp (getzep 1.1.5) appelle le modèle ghost via la porte avec le client
   `AsyncOpenAI` d'`openai>=3`, qui forge l'en-tête `User-Agent: AsyncOpenAI/Python 3.58.0`. `appelant_deduit()` ne
   connaissait que `openai/python` (Hermes) et `python-httpx` (ancien client graphiti) → retour « inconnu » → 403 → aucun
   épisode ingéré. Ajout d'une branche `asyncopenai/python → graphiti?ua` (déjà dans la liste ghost, cas « a »), placée
   APRÈS la branche Hermes : Hermes (`openai/python`) reste intact. Appliqué en direct sur `/opt/porte/porte_proxy.py` et
   aligné dans la source `~/empire-ia/porte/porte_proxy.py` (la source était en retard : il lui manquait aussi la branche
   `python-httpx` d'une session antérieure — risque de régression au prochain `installer.sh`). Vérifié : UA graphiti →
   200, témoin bidon → 403, Hermes → 200, porte `/sante` → 200.

2. **Embedder 11434 injoignable.** La migration de Honcho en Nomad (#731) a enfermé Ollama (nomic-embed-text) dans le
   réseau bridge du groupe honcho : seuls `api`/`mcp` étaient publiés, pas `11434`. Graphiti (réseau hôte de la tour)
   visait `127.0.0.1:11434` → « Connection error » après extraction. Publication d'un port statique `ollama` 11434 sur
   l'hôte dans le job honcho (volumes `honcho_pgdata` et `/mnt/hdd/vole/ollama` conservés, déploiement réussi, aucun
   dégât). Ce fichier force en plus l'adresse de l'embedder côté rôle `graphiti_tour` (`graphiti_tour_ollama_url_forcee`),
   car sa découverte `docker port honcho-ollama` est morte depuis la migration.

**Preuve métier (mesure directe FalkorDB)** : graphe `empire` 0 → 8 nœuds, 13 relations (« Ocyan dirige l'Empire IA », « La
tour héberge FalkorDB »…) ; le canari officiel `graphiti-preuve` remplit aussi son graphe `canari-graphiti` (5 nœuds). La
chaîne complète — extraction (porte ghost) + `/v1/embeddings` (nomic) + écritures — est en 200.

Dette de vérité notée (hors de cette PR) : le job Nomad `honcho` n'est codifié NULLE PART dans gitops (la migration #731
ne l'a pas déposé dans `nomad/jobs/`). La publication du port Ollama vit donc seulement dans le magasin de jobs Nomad +
une sauvegarde JSON ; à reporter à Ocyan pour codifier le job honcho entier proprement.
