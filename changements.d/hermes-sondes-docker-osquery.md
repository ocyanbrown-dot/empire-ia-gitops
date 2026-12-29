## 29/12 : Hermes (alertes), sondes Docker et osquery remises dans le modèle de Gatus (FOCUS point 4)

- `docker-conteneurs-attendus` (fiche 124) et `osquery-canari` (fiche 112) n'étaient posées qu'à la main : le déploiement
  du 29/12 04:07Z les a effacées, et `couverture-sondes-corps` est passée au rouge (115 à 116 fiches sans sonde).
- Les deux sont maintenant dans `roles/gatus_preuves/templates/56-modules.yaml.j2`, avec un test.
