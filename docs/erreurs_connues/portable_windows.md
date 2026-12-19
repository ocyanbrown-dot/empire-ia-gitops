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
