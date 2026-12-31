# Erreurs connues : etat_runtime, avec gitleaks (gitleaks/gitleaks)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT le changement, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : binaire gitleaks de ~/.local/bin sur le VPS (etat_runtime_gitleaks), posé avant le dépôt ; version
  jamais relue par le dépôt (dernière publiée : v8.30.1, lue par git ls-remote le 19/12)
- Lu le : 19/12 11:40 ET, par : session charte (issue #496)
- Sources lues :
  - issues : `api.github.com/search/issues` sur repo:gitleaks/gitleaks is:issue, titres « deprecated », « exit code »,
    « staged », « no-git », « aws access key », « dir command » ; 18 titres lus
  - notes de version : non lues (version installée inconnue)
  - doc : README (git --staged, --redact, --exit-code par défaut 1)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | « gitleaks git --staged » ne trouve pas un secret dans un fichier indexé | relecture de l'index qui saute des fichiers | v8 récentes (ouverte) | oui : etat_runtime relit l'index privé avec git --staged | 5 | 2 | 5 | canari à chaque battement : faux jeton dans l'index d'un dépôt de test, code 1 attendu, lu par Prometheus | tests/test_gitleaks_canari.py | #2281 (ouverte), #2337 (ouverte, fichiers vus comme binaires) |
| 2 | « no leaks found » et code 0 quand git log écrit sur stderr | erreur de git avalée | v8 (ouverte) | oui : un 0 serait pris pour un état propre | 5 | 2 | 5 | même canari : un 0 sur l'index de test rend la preuve fausse | tests/test_gitleaks_canari.py | #2129 (ouverte) |
| 3 | code 0 avec des options invalides | erreur d'options non remontée | v8 (ouverte) | oui si une option change à une montée de version | 4 | 1 | 4 | même canari, mêmes options que le commit | tests/test_gitleaks_canari.py | #1464 (ouverte), #720 |
| 4 | fichier du collecteur textfile pas encore là ou pas à l'utilisateur | dossier à root ; rôle node_exporter pas encore rejoué | toutes | oui au premier battement | 2 | 3 | 2 | fichier créé à l'utilisateur par le rôle node_exporter, écriture en place (unsafe_writes), échec d'écriture sans arrêt du passage : preuve ILLISIBLE | tests/test_gitleaks_canari.py | node_exporter (textfile collector) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 27/12 et 31/12 | canari à 0 sur un seul passage, bon au suivant le 27/12 | défaut du canari : jeton tiré avec répétitions, ignoré par gitleaks quand son entropie ne dépasse pas 3 (règle aws-access-token). Lien avec ces deux passages très probable, non prouvé : le jeton est supprimé après l'essai | 16 lettres toutes différentes, tests/test_gitleaks_canari_entropie.py (#1007) |
