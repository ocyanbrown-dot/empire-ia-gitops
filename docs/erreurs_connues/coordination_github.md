# Erreurs connues : rôle coordination_github (github/github-mcp-server)

Base d'erreurs connues, [R-15]. Écrite le 18/12 après la panne de l'essai complet de main.

- Version figée : 2.4.1 (roles/coordination_github/defaults/main.yml)
- Lu le : 18/12 19:30 ET, par : session GitOps (Claude)
- Sources lues : journal de l'essai complet de main du 18/12 19:12 ET (job Molecule) ; adresses de téléchargement de la
  release v2.4.1 vérifiées (code 200 pour l'archive Linux x86_64 et le fichier de sommes). Issues de github/github-mcp-server :
  pas encore lues, à faire avant la prochaine montée de version.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Essai complet rouge : « API rate limit exceeded » sur la lecture de la release | API de GitHub sans jeton : 60 lectures par heure par adresse, partagée par la machine de test | toutes | oui : vécu le 18/12 19:12 ET, la branche valide n'avançait plus | 4 | 4 | 2 | release prise par ses adresses de téléchargement, hors API | tests/test_coordination_sans_api.py | journal du CI 18/12 |
| 2 | Téléchargement en 404 après une montée de version | noms des fichiers de release changés par le projet | à chaque montée de version | oui : Renovate monte la version | 3 | 2 | 2 | get_url échoue en 404 dans l'essai de la PR de Renovate, avant la production | essai Molecule du rôle | adresses vérifiées le 18/12 |
