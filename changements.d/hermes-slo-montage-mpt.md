### verite : objectif montage-mpt chargé, sondes à cause connue à part (FOCUS point 4 et point 2)

- Alerte SondeGatusRouge du 31/12 04:48Z sur `slo-sloth-specs` : 96 fichiers slo/, 95 chargés. #977 a ajouté
  `slo/montage-mpt.yaml` sans inscrire `montage-mpt` dans `verite_slo`. C'est ajouté. Refs #342.
- `preuve-aide-rapport`, `preuve-renovate-tableau`, `transaction-glm` et leurs sondes slo-* : cause prouvée, réparation en
  attente (#706). Chaque sonde nouvelle les renvoyait à Hermes. Elles rejoignent le groupe des causes connues (#724) :
  toujours rouges, toujours envoyées à Hermes, mais plus avec les alertes nouvelles.
- Preuve : tests/test_slo_tous_charges.py et tests/test_sondes_connues_groupe.py.
