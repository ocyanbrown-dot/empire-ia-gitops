### Intégration : pannes connues de Nomad et garde par rôle touché ([R-15])

- docs/erreurs_connues/nomad.md : 14 pannes connues (issues hashicorp/nomad), dont la panne Windows du portable
  (#5298, #26071) ; docs/erreurs_connues/portable_windows.md renvoie aux lignes Windows.
- ci/pannes_connues.py, appelé par ci/molecule_lots.sh (job 2a, qui a la différence exacte avec main) : une PR qui
  touche roles/<rôle>/ est rouge si docs/erreurs_connues/<rôle>.md est absent ou sans panne remplie.
