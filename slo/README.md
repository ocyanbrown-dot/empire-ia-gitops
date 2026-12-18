# Objectifs des modules (format natif de Sloth prometheus/v1, compilés par Sloth en règles Prometheus)

Règle d'Ocyan du 17/12 (docs/REGLES_PRODUCTION.md) : un module est EN SERVICE quand sa raison d'être et sa mission
sont écrites et que son SLO de résultat, mesuré par Prometheus (vérificateur indépendant), est tenu en ce moment.
Un fichier par module, au format natif de Sloth (oui d'Ocyan 18/12 18:13Z, remplace OpenSLO) : chaque objectif porte
ses alertes page et ticket (multi-fenêtres). La raison d'être et la mission (« Ce module fait X ») vivent dans la fiche
de docs/SLO_MODULES.json, contrôlée par policy/registre.
La fenêtre du SLO est de 30 jours (budget d'erreur, seule fenêtre que Sloth accepte) ; « en ce moment » se lit sur
la fenêtre de 5 minutes (`slo:sli_error:ratio_rate5m`), que Gatus interroge pour répondre OUI ou NON.
Sloth (slok/sloth v0.16.0) tourne sur la tour à chaque passage d'ansible-pull : slo/ -> règles -> Prometheus.
