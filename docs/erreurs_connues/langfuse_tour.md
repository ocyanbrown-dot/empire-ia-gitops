# Erreurs connues : rôle langfuse_tour (statsd_exporter, prometheus/statsd_exporter, image prom/statsd-exporter)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) quand l'empreinte de l'image est passée
dans la même valeur que l'étiquette. L'image ne change pas : même étiquette v0.31.0, même empreinte.

- Version figée : roles/langfuse_tour/defaults/main.yml (langfuse_tour_statsd_version)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : renovate.json (motif « étiquette@sha256 ») ; titres seulement.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Renovate monte l'étiquette, l'empreinte reste l'ancienne, Docker garde l'ancienne image | empreinte dans une variable à part | avant le 19/12 | oui, corrigé ici | 3 | 5 | 4 | étiquette@empreinte dans une seule valeur | tests/test_renovate_couverture.py (test_images_docker_etiquette_et_empreinte_ensemble) | notre installation |
| 2 | Correspondances StatsD refusées par une nouvelle version | format du fichier de correspondances | toute montée majeure | oui : compteurs des files de Langfuse | 2 | 2 | 3 | majeures approuvées à la main (renovate.json) | à écrire | titres seulement |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
