## 23/12 16:22Z : session claude-rc, job honcho — publier le port Ollama (dépôt remis à la vérité) (FOCUS point 6)

Le job Nomad `honcho` (nomad/jobs/honcho.nomad.hcl, migration #731) ne publiait que `api`/`mcp` : Ollama
(nomic-embed-text, embedder de Graphiti) restait enfermé dans le réseau bridge du groupe. Graphiti (serveur MCP, réseau
hôte de la tour) vise `127.0.0.1:11434` → « Connection error » après extraction → base VIDE malgré l'enveloppe verte
(#707/#742). Le correctif avait été appliqué EN DIRECT (port statique 11434 publié sur l'hôte via `nomad job run`), mais
le HCL du dépôt ne le portait pas → dérive dépôt↔live.

Cette PR ajoute le port `ollama` (static 11434, to 11434) au bloc network du groupe honcho. Ollama écoute 0.0.0.0:11434
dans le netns ; Nomad mappe l'hôte 11434 vers lui. Complète la PR #743 (host_vars/tour.yml force déjà
`graphiti_tour_ollama_url_forcee: http://127.0.0.1:11434`).

**Parité vérifiée** : `nomad job plan` du HCL (avec le port) contre le job live = « 1 ignore / All tasks successfully
allocated », AUCUN changement. Le dépôt == le running. Aucune application nécessaire (déjà live) ; l'apply ansible-pull
est de toute façon figé (#714).
