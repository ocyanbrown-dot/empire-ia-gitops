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
| 2 | Une machine Windows jouée sous Mitogen fige le passage | Mitogen ne gère pas les cibles Windows (pas de Python, PowerShell) | toutes | oui : le portable ; vu le 18/12 22:49 ET (octet 0xae hors UTF-8), Mitogen coupé sur la tour | 4 | 3 | 2 | plays du portable en stratégie normale (site.yml) | tests/test_portable_sans_mitogen.py | documentation de Mitogen pour Ansible (cibles prises en charge) |
| 3 | Mitogen reste coupé pour toujours après une seule panne corrigée | la tour n'avait aucun repère de nouvel essai (le VPS en a un : gitops_mitogen_reessai) | notre installation | oui : « Mitogen coupé » lu le 19/12 03:52Z, aucun gain lisible | 2 | 4 | 3 | ansible_pull_tour_mitogen_reessai lève .coupe une fois par valeur ; une nouvelle panne recoupe | tests/test_mitogen_gain_mesure.py | notre installation |
| 4 | Battements sautés en silence pendant des heures quand les passages se suivent | flock -n abandonne (code 75, compté comme réussi) si un passage tient le verrou, et un passage ne joue que les rôles touchés | notre installation | oui : 7 battements de 0 s le 29/12 de 04:00Z à 06:00Z, canari de gitleaks périmé, module 9 de 5 à 2 | 3 | 3 | 4 | flock -w 3600 : le battement attend la fin du passage | tests/test_battements_attendent_verrou.py | notre installation |
