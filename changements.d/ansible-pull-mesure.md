### Intégration : mesure d'ansible-pull toujours lisible ([F-26], charte)

- 19/12 22:44 ET : slo-ansible-pull « erreur 5 min illisible ». La comparaison sans bool de slo/ansible-pull.yaml
  filtrait les échantillons hors synchro : l'erreur devenait absente au lieu de 100 %. Avec bool, chaque minute vaut
  0 ou 1, une mesure absente compte comme une erreur ; pas de 1 min (le pas de 30 s chargeait trop d'échantillons sur
  3 jours). Test promtool outils/tests_prometheus/sloth_ansible_pull.yml (en synchro 0, hors synchro 1, sans mesure 1).
