# Erreurs connues : rôle verite (prometheus/prometheus, Alertmanager, blackbox_exporter, Sloth)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant de faire lire etat/garde_derive.txt à chaque passage par le
premier play de site.yml (lecture seule de l'API HTTP de Prometheus de la tour, rien d'autre ne change).

- Version figée : roles/verite/defaults/main.yml (prometheus_version 3.17.0, alertmanager_version, sloth_version)
- Lu le : 19/12 21:22 ET, par : session GitOps (Claude)
- Sources lues : gh api search/issues sur prometheus/prometheus, « "api/v1/rules" is:issue » (35 résultats, 8 titres
  lus). Titres seulement : à confirmer par la lecture des issues avant la prochaine montée de version.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Prometheus injoignable depuis le VPS (tour éteinte, maillage coupé) | réseau | toutes | oui : la lecture part du VPS vers 100.64.0.2 | 3 | 3 | 1 | lecture en failed_when false, délai 15 s, écrit « NON MESURÉ », jamais inventé | tests/test_racine_tour_visible.py (rendu) | lecture du rôle |
| 2 | Règles d'alerte en cours de restauration : /api/v1/rules lent ou bloqué au démarrage de Prometheus | ActiveAlerts() bloqué pendant la restauration | corrigée avant 3.x | non : version 3.17.0 | 2 | 1 | 3 | délai 15 s sur la lecture | à écrire | #13136 (titre) |
| 3 | Rechargement raté d'un fichier de règles : config à moitié appliquée, sans retour en arrière | reloadConfig sans rollback | ouverte | oui si une règle Sloth générée est invalide | 4 | 2 | 4 | promtool check rules avant chargement (rôle verite) | à écrire | #20773 (titre) |
| 4 | Rapport garde_derive.txt périmé : écrit seulement quand le rôle verite rejoue | passage par rôles touchés seulement | notre code | oui : fichier daté du 18/12 16:44 ET lu le 19/12 21:15 ET | 4 | 5 | 4 | lu par le premier play de site.yml à chaque passage | tests/test_racine_tour_visible.py::test_verdict_de_l_eau_lu_a_chaque_passage | etat/garde_derive.txt |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 | garde_derive.txt vieux de 4 h 30 | rapport dans gatus.yml, joué seulement si verite est touché | garde_derive.yml lu par le premier play, test ci-dessus |
