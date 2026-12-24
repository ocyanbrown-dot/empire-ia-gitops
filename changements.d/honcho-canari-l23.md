## Honcho (#3) : canari repointé sur la vraie preuve métier (l23-intention-honcho)

FOCUS point 6 (tous les modules EN SERVICE).

La fiche 3 (Honcho) avait son canari sur `honcho-canari`, une série jamais poussée (endpoint
inexistant en live) : le module restait plafonné à 4.0 (« canari absent »). Le canari pointe
désormais sur `l23-intention-honcho`, le battement du vrai programme Honcho (contexte d'intention
rendu, group production), vert en live. Le SLI de `slo/honcho.yaml` suit le même repointage
(`honcho|l23-intention-honcho`). Aucune enveloppe creuse : la preuve mesure le travail métier réel,
pas un `/health` à 200. Déploiement tour chirurgical (sloth generate + Prometheus /-/reload +
re-render du registre verite), aucun reconcile complet.
