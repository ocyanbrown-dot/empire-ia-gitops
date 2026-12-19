# Erreurs connues : rôle prefect_serveur (exporteur PrefectHQ/prometheus-prefect-exporter)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) quand l'empreinte de l'image de
l'exporteur est passée dans la même valeur que l'étiquette. L'image ne change pas : 5.3.0, même empreinte.

- Version figée : roles/prefect_serveur/defaults/main.yml (prefect_exporteur_version)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : renovate.json ; titres seulement.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Renovate monte l'étiquette, l'empreinte reste l'ancienne, Docker garde l'ancienne image | empreinte dans une variable à part | avant le 19/12 | oui, corrigé ici | 3 | 5 | 4 | étiquette@empreinte dans une seule valeur | tests/test_renovate_couverture.py | notre installation |
| 2 | Exporteur plus récent que l'API du serveur Prefect | l'exporteur lit l'API de Prefect 3.9.8 | toute montée | oui | 2 | 2 | 3 | aucune encore : lire les notes de version dans la PR de Renovate | à écrire | titres seulement |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 | supprimer un pool encore utilisé (exécutions ou worker rattachés) | précaution avant la suppression des pools « tour » et « vps » demandée par Ocyan | suppression seulement avec 0 exécution et 0 worker lus juste avant, sinon gardé et noté ; tests/test_prefect_pools_retires.py |
