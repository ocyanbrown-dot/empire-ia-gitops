# Erreurs connues : rôle gitops_racine (minuterie root, ansible-playbook d'ansible/ansible et Git)

Base d'erreurs connues (Known Error Database, ITIL 4), [R-15]. Écrite le 19/12 quand le script root a appris à compter
comme changé un rôle root qui lit le fichier d'un autre rôle (plafonds de CPU de roles/eau/defaults/main.yml lus par le
rôle nomad, Ocyan 19/12 03:26Z « Nomad, il devrait être autonome. Puis respecter les limites »).

- Version figée : ansible-core 2.21.7 (roles/gitops_racine/files/requirements-racine.txt), Git d'Ubuntu
- Lu le : 19/12 03:45 ET, par : session nomad-plafonds (Claude)
- Sources lues :
  - issues : gh api search/issues sur ansible/ansible : « list-tasks tags » (152, 7 premiers titres lus), « skip-tags
    import_role » (7 titres lus) ; texte lu pour #83181 et #82670
  - doc : ansible-playbook --list-tasks, --skip-tags ; git diff --quiet avec chemins

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Rôle root qui lit le fichier d'un autre rôle (plafonds de roles/eau/defaults/main.yml) jamais rejoué quand ce fichier change : l'ancienne valeur reste jusqu'au passage complet des 6 h | le script ne comparait que roles/<rôle> | notre script (jusqu'au 19/12) | oui : rôle nomad (réservation CPU des clients) | 3 | 4 | 4 | lus_par : le rôle compte comme changé quand un chemin roles/<autre>/... qu'il nomme change | tests/test_nomad_plafonds.py::test_racine_rejoue_le_role_qui_lit_le_fichier | notre installation |
| 2 | --list-tasks affiche un include_tasks sans nom ni fichier (« include_tasks TAGS: [...] ») : la ligne n'a pas la forme « rôle : tâche » | sortie d'ansible-playbook (idée de fonction ouverte) | ouverte | peu : les plays root importent leurs rôles (roles:, import_role) ; une ligne sans rôle fait jouer tout ce qui porte ses étiquettes (rien n'est sauté à tort) | 2 | 1 | 3 | aucun : une liste illisible fait le passage entier | à écrire | #83181 (lue) |
| 3 | Validation des arguments d'un rôle (argument_specs) jouée pour des plays non visés par --tags ou --skip-tags | tâche de validation sans les étiquettes du play | fermée le 13/02/2024 | non : aucun rôle root n'a de meta/argument_specs.yml | 2 | 1 | 3 | aucun | à écrire | #82670 (lue) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
