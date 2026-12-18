# Erreurs connues : <module> (<dépôt owner/nom>)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : <version, et le fichier qui la fige>
- Lu le : <JJ/MM HH:MM ET>, par : <session>
- Sources lues :
  - issues : <requêtes search_issues de github-mcp-server, ou gh api, avec leurs filtres> ; <N> issues lues
  - notes de version : de <notre version> à <dernière version>
  - doc de dépannage, de mise à niveau, FAQ : <adresses>
  - failles connues : Trivy, <date>

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | 1 à 5 | 1 à 5 | 1 à 5 | | | |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
