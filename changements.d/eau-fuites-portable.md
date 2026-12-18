# Intégration : eau, recherche de secrets du dépôt public sur le portable (TruffleHog par Prefect)

Premier vrai travail récurrent du portable (coordination 18/12 17:19Z) : TruffleHog (trufflesecurity/trufflehog, même
version que le VPS et la tour) cherche les secrets dans tout l'historique du dépôt public empire-ia-gitops, toutes les
heures, en déploiement Prefect sur la file « portable » du pool « eau ». Le portable reçoit TruffleHog et MinGit
(git-for-windows, archive officielle portable) vérifiés par leur somme SHA-256. Un secret vérifié fait échouer
l'exécution ; le résultat ne garde jamais la valeur d'un secret. Comble pour le dépôt public le TROU de porte-sentinelle.

`roles/prefect_worker/files/fuites_depot.py` ajouté à ci/regles/pieces_depot.txt : colle seulement (lance TruffleHog,
lit son JSON, déclare le déploiement Prefect). Aucun module officiel ne relie TruffleHog à une file Prefect ; la
recherche et la vérification restent celles de TruffleHog.
