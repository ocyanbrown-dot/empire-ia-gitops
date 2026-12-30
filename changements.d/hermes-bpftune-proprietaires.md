### bpftune : l'archive extraite à la racine ne change plus le propriétaire de / (FOCUS point 6)

- Alerte SloBudgetAideTravail du 30/12. L'archive de bpftune contient ses dossiers au nom de godadmin ; extraite en root,
  elle a donné `/`, `/etc`, `/usr` et `/var` du VPS à godadmin. systemd-tmpfiles refuse alors de recréer `/run/aide`
  après un redémarrage, et aide échoue (cause mesurée : #706, relevé du 30/12 23:08Z).
- `extra_opts: [--no-same-owner]` : les fichiers extraits sont à root. Évite la récidive seulement : le VPS actuel se
  répare par les commandes root de #706 (`creates:` saute l'extraction quand bpftune est déjà là).
- Test : tests/test_bpftune_proprietaires.py. Refs #706.
