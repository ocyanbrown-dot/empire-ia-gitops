### Fausse alerte ServiceHorsNomad sur user-runtime-dir@993 (FOCUS point 4, #667)

- systemd crée `user-runtime-dir@N.service` avec `user@N.service` à l'ouverture d'une session. La règle n'écartait que
  `user@N` : la session sftp de `prefect-resultats` (uid 993) sur la tour sonnait comme un service lancé hors de Nomad.
- Règle : `user(-runtime-dir)?@[0-9]+`. Test promtool : outils/tests_prometheus/service_hors_nomad.yml, rouge avant,
  vert après.
