# Erreurs connues : osquery (osquery/osquery)

Base d'erreurs connues (Known Error Database, ITIL 4), selon docs/RAPPELS.md [R-15]. Une ligne par panne qui peut nous toucher.

- Version figée : paquet du dépôt apt officiel d'osquery (roles/osquery)
- Lu le : 19/12 01:58 ET, par : session GitOps (intégrateur)
- Sources lues : passage de la tour du 19/12 06:54Z (etat/resume_gitops_tour.txt) ; doc du module ansible.builtin.deb822_repository

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | dépôt apt d'osquery refusé sur une machine neuve (« python3-debian is not installed, and install_python_debian is False ») | ansible.builtin.deb822_repository demande python3-debian, absent d'une Ubuntu neuve | toutes | oui, sur toute machine neuve (vu sur Ubuntu WSL2 du portable le 19/12 pour le dépôt de HashiCorp) | 3 | 2 | 1 | install_python_debian: true (option officielle du module) | tests/test_python_debian.py | passage du 19/12 06:54Z |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
