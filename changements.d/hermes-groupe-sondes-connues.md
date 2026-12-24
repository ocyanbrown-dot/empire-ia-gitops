### Les sondes rouges à cause connue ont leur propre groupe vers Hermes (FOCUS point 2, #724)

- Backstage canari et témoin (#711) et bpftune du VPS (#121) restent rouges en attendant leur réparation. Dans le groupe
  commun des sondes, chaque sonde qui clignotait les renvoyait à Hermes comme nouvelles : un appel de modèle pour rien.
- Une sous-route d'Alertmanager leur donne un groupe à part ; récepteur et délais inchangés. À retirer une fois réparées.
  Test : tests/test_sondes_connues_groupe.py.
