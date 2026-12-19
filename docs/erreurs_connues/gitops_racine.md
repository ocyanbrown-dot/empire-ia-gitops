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
| 4 | Essai à blanc (--check) en échec sur une tâche root qui lit ou écrit sous ~/empire-ia : rien n'est appliqué, à chaque passage | sur la tour, ~/empire-ia est un montage sshfs (FUSE) de godadmin ; sans allow_root, FUSE refuse tout accès à root (stat en « Permission denied »), et le module stat échoue sur toute erreur autre que « fichier absent » | toutes | oui : racine-tour rouge « essai » le 19/12 (stat de l'archive de bpftune, preuve de docker_data_root) | 4 | 4 | 4 | aucune tâche root de la tour sous ~/empire-ia sans garde (lecture en failed_when: false, sinon une variable *_lisible) ; preuves root dans /var/lib/empire-ia (0755, fichiers 0644) | tests/test_racine_essai.py::test_aucune_tache_root_de_la_tour_sous_le_montage_sshfs_sans_garde | libfuse/libfuse #1233 et #1491 (titres lus, allow_root) ; code du module stat d'ansible-core (lu le 19/12) |
| 5 | L'essai à blanc prend une autre voie que l'application | une commande enregistrée sans check_mode: false est sautée à blanc (stdout vide, rc 0, skipped) ; une tâche suivante jouée à blanc décide sur sa sortie | toutes | oui : apt-cache policy bpftune vide à blanc = toujours la voie de l'archive | 3 | 3 | 4 | check_mode: false sur les lectures seules ; sinon « is not skipped », « \| default » ou garde not ansible_check_mode | tests/test_racine_essai.py::test_aucune_sortie_de_commande_sautee_a_blanc_lue_par_l_essai | ansible/ansible #20357 (titre lu : « Ansible Skip (check mode) logic mismatch ») ; code du module command d'ansible-core 2.22 (lu le 19/12) |
| 6 | Passage root rouge sans cause lisible depuis le VPS | résumé dans /var/log/empire-gitops-racine (0750, root) ; la copie vers ~/empire-ia/etat échoue sans bruit sur la tour (sshfs illisible par root) | notre script (jusqu'au 19/12) | oui : racine-tour rouge « essai » du 19/12 08:51Z sans cause | 3 | 5 | 5 | résumé écrit ligne par ligne dans /var/lib/empire-ia/resume_gitops_racine_<hôte>.txt (0644), avec les 3 premières tâches en échec ; recopié par le premier play de site.yml | tests/test_racine_essai.py::test_resume_root_public_et_recopie | notre installation |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 08:51Z | racine-tour rouge « essai » à chaque passage (environ 1 h d'écart), rien appliqué (hdd_deplacement root, docker_data_root, réglages Nomad) | stat de l'archive de bpftune sous ~/empire-ia, montage sshfs de godadmin illisible par root (essai à blanc compris) ; apt-cache policy sauté à blanc | lignes 4, 5 et 6 ; roles/bpftune, roles/docker_data_root ; tests/test_racine_essai.py |
