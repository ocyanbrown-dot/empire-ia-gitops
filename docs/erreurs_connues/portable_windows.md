# Erreurs connues : rôle portable_windows (Nomad, worker Prefect et réglages sur le portable Windows)

Base d'erreurs connues, [R-15]. Le rôle pose l'agent Nomad du portable : ses pannes Windows sont dans
docs/erreurs_connues/nomad.md (lignes 1 à 14) et valent pour ce rôle. Lignes propres au rôle ci-dessous.

- Lu le : 18/12 19:05 ET, par : session GitOps (Claude)
- Sources lues : docs/erreurs_connues/nomad.md ; pannes vécues sur le portable le 18/12. Pannes du worker Prefect sous
  Windows (PrefectHQ/prefect) : pas encore lues, à ajouter avant de toucher prefect.yml.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Agent Nomad du portable absent de Nomad, code 1 sans journal | empreinte réseau sans network_interface (nomad.md ligne 1) | Nomad 2.1.1 Windows | oui, vécu 18/12 18:53 | 5 | 5 | 2 | network_interface sur 100.64.0.0/10 | tests/test_portable_interface_reseau.py | nomad.md |
| 2 | Passage figé sur une tâche déléguée au portable | Mitogen ne gère pas Windows | toutes | oui, vécu 18/12 18:11 | 5 | 4 | 3 | stratégie normale, timeout par tâche, task_timeout 1200 | tests/test_portable_sans_mitogen.py, tests/test_delai_par_tache.py | site.yml |
| 3 | nomad.exe jamais remplacé à la montée de version | win_unzip avec creates | notre rôle | oui | 4 | 4 | 3 | à corriger | à écrire | nomad.md ligne 14 |
| 4 | Installeur MSI de Tailscale absent de pkgs.tailscale.com/stable pour la version figée | « latest » remplacé par tailscale_version_windows 1.106.6 (19/12, issue #21), adresse pas relue d'ici (hôte injoignable depuis la session) | 1.106.6 | seulement sur un portable sans Tailscale (l'installeur ne passe que s'il manque) | 2 | 1 | 2 | adresse vérifiée par lychee sur chaque PR (outils/liens_roles.py) | barrière « liens » de la CI | notre installation |
| 5 | Somme SHA-256 de TruffleHog ou de MinGit restée à l'ancienne version après une PR de Renovate | Renovate ne monte que la version | toute montée | oui | 3 | 5 | 1 | <outil>_portable_sha256_version doit valoir la version | tests/test_renovate_couverture.py (test_somme_figee_suit_sa_version) | notre installation |
| 8 | Plafond du portable recopié dans le rôle, resté à l'ancienne valeur quand Ocyan change eau_plafonds_pct | deux sources pour un chiffre ([F-26]) | notre rôle (jusqu'au 19/12) | oui | 3 | 3 | 3 | portable_plafond_cpu lu par lookup dans roles/eau/defaults/main.yml ; le rôle est rejoué quand ce fichier change (roles_a_jouer.py) | tests/test_nomad_plafonds.py::test_plafonds_une_seule_source | notre installation |
| 6 | MSI de windows_exporter qui ne se réinstalle pas après une désinstallation | fichier de configuration laissé derrière (CONFIG_FILE) | 0.30.1, fermée le 23/01/2025 | peu : pas de CONFIG_FILE chez nous ; désinstallation puis réinstallation quand les arguments changent (collecteur process ajouté le 19/12) | 3 | 1 | 3 | arguments gardés dans arguments.txt, réinstallation seulement s'ils changent ; échec écrit dans le passage (bloc rescue) | tests/test_prefect_reprises.py | prometheus-community/windows_exporter#1845 (lue) |
| 7 | Prefect du portable sans paramiko : stockage partagé des résultats impossible | paquet ajouté oublié | notre rôle | oui | 2 | 2 | 2 | « uv tool install … --with paramiko » (même version que la tour, Renovate) ; sans lui le flux garde ses résultats sur le portable | tests/test_prefect_reprises.py | notre installation |
