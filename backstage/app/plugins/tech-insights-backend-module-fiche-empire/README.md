# @internal/backstage-plugin-tech-insights-backend-module-fiche-empire

Module Tech Insights créé par l'outil officiel (`backstage-cli new --select backend-plugin-module`). Il donne à Tech
Insights un fait par champ de la fiche obligatoire de la charte des statuts (annotations `empire-ia/*` des entités du
catalogue), valeur telle quelle. Les règles de la fiche complète sont dans `app-config.yaml`
(`techInsights.factChecker.checks`), lues par le vérificateur officiel json-rules-engine (module jsonfc).

Pourquoi un module : aucun des trois récupérateurs intégrés de Tech Insights ne lit une annotation choisie
(entityMetadataFactRetriever, entityOwnershipFactRetriever, techdocsFactRetriever) ; le README officiel du backend de
Tech Insights demande un module sur le point d'extension `techInsightsFactRetrieversExtensionPoint` pour tout autre fait.
