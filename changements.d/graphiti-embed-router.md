## Graphiti : embedder aligné sur l'embed-router (dépôt==live) — FOCUS point 6

Le défaut `graphiti_tour_ollama_url_forcee` pointait sur `http://100.64.0.4:11434`
(ancien nomic sur portable1, machine morte, HTTP 000). Le live utilise déjà la porte
embed-router `http://100.64.0.1:4001/v1` (#847/#848, répartit sur les moteurs ollama-embed).
Le réconciliateur ansible-pull étant de nouveau actif, un passage aurait reverté Graphiti
vers l'embedder mort et sa sonde `/api/tags` aurait fait échouer l'apply (l'embed-router est
OpenAI-compat : 404 sur `/api/tags`, 200 sur `/v1/models`). Défaut repointé sur `4001` et sonde
de santé sur `/v1/models`. Garde dépôt==live.
Refs #742
