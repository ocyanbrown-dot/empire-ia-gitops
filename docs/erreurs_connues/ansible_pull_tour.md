# Erreurs connues : rôle ansible_pull_tour (Mitogen du contrôleur de la tour, mitogen-hq/mitogen)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) quand ansible_pull_tour_mitogen_version a
reçu sa ligne « # renovate: ». Aucune version n'a changé dans cette PR. Les pannes de Mitogen sont dans
docs/erreurs_connues/ansible_pull.md et valent pour ce rôle.

- Version figée : roles/ansible_pull_tour/defaults/main.yml (ansible_pull_tour_mitogen_version 0.3.55)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : docs/erreurs_connues/ansible_pull.md ; titres seulement.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Tour et VPS sur deux versions de Mitogen | deux variables, une par contrôleur | toute PR qui n'en monte qu'une | oui | 2 | 2 | 2 | même depName pypi mitogen dans les deux rôles : Renovate les monte dans la même PR groupée | à écrire | notre installation |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
