## 19/12 22:45Z : session eau, fin de la bascule de la file Prefect « portable » (FOCUS point 3)

- Cause lue dans le journal du worker portable_linux-docker (allocation Nomad 887f4696) : 30 exécutions de la file
  portable Crashed, « No such file or directory: '/tmp/…prefect/C:\\empire-ia\\prefect\\canari' » (24) et « …\\secrets »
  (6). Deux workers écoutaient la file : le Windows (dossiers C:\) et le conteneur Linux (aucun dossier de flux).
  Budget de prefect-flux-finis (fiche 19) à -4,33 le 19/12 22:20Z.
- Le worker Windows quitte la file portable (il garde commun et nomad, code tiré du dépôt). canari-portable et
  fuites-depot-portable tirent leur code du dépôt (git_clone, branche valide, option --depot) et sont déployés par la
  tour ; portable_windows ne les redéploie plus avec des chemins C:\. Oui d'Ocyan 19/12 (« je dis oui »).
- Test : tests/test_portable_file_bascule.py (5 rouges sur main, verts après). Panne n° 34 de
  docs/erreurs_connues/prefect_worker.md.
