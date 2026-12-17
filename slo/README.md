# Objectifs des modules (OpenSLO v1alpha, compilés par Sloth en règles Prometheus)

Règle d'Ocyan du 17/12 (docs/REGLES_PRODUCTION.md) : un module est EN SERVICE quand sa raison d'être et sa mission
sont écrites et que son SLO de résultat, mesuré par Prometheus (vérificateur indépendant), est tenu en ce moment.
Un fichier par module. `metadata.annotations` porte la raison d'être et la mission (« Ce module fait X »).
La fenêtre du SLO est de 30 jours (budget d'erreur, seule fenêtre que Sloth accepte) ; « en ce moment » se lit sur
la fenêtre de 5 minutes (`slo:sli_error:ratio_rate5m`), que Gatus interroge pour répondre OUI ou NON.
Sloth (slok/sloth v0.16.0) tourne sur la tour à chaque passage d'ansible-pull : slo/ -> règles -> Prometheus.
