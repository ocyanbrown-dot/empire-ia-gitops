- Module 336 (Horizon) EN SERVICE — veille IA en direct (FOCUS point 1). Un flux Prefect `horizon` (pool eau, file
  tour, toutes les 4 h, roles/prefect_worker/files/horizon_veille.py) collecte les nouveautés IA sur RSSHub (module 337,
  routes Hacker News datées et anonymes), écarte par une clé stable les liens déjà vus (mémoire etat/horizon_vus.json,
  0 re-traitement d'un lien connu), note chaque élément neuf (pertinence IA + fraîcheur), écrit le résumé
  etat/horizon_veille.json+.txt (lisible par Hermes) et pousse la sonde Gatus `horizon-veille` VERTE seulement si la
  passe a au moins un élément nouveau. Aucun appel de LLM dans ce palier (code seulement). SLO slo/horizon.yaml
  (horizon-travail) sur la sonde de travail, fiche docs/SLO_MODULES.json 336. L'enrichissement GLM flash et la source
  changedetection (jeton root) sont documentés en v2 (hors surface de ce dépôt, hors geste autonome).
