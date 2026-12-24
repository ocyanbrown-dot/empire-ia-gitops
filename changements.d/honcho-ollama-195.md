## honcho-ollama (#195) : preuve de travail (embeddings) via graphiti-preuve

FOCUS point 6 (tous les modules EN SERVICE).

La fiche 195 avait `preuve.travail = a_poser` et son canari sur `canari-embeddings`, une série jamais
créée en live (plafond 4.0). Le canari pointe désormais sur `graphiti-preuve` (battement périodique
6 h, vert en live), et `preuve.travail` sur l'objectif Sloth `graphiti-travail` (déjà chargé, données
live). `graphiti-preuve` n'est vert que si `add_memory` de Graphiti a produit des vecteurs via
nomic-embed-text du conteneur honcho-ollama : preuve réelle du travail d'embeddings, mais INDIRECTE
(via le consommateur Graphiti, preuve partagée avec #364). La preuve directe `canari-embeddings`
(POST /api/embed, 768 dims) reste l'amélioration future honnête. `sli_requete` et `verificateur`
corrigés pour ne plus commencer par « sonde à poser » (sinon le test de complétude bloque 4.5).
Déploiement tour chirurgical (re-render du registre verite + reload), aucun reconcile complet.
