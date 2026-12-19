### node_exporter en job Nomad system (FOCUS point 3, [F-27], #239, lot B)

- nomad/jobs/node-exporter.nomad.hcl : node_exporter 1.13.1 (release officielle, somme SHA-256 vérifiée par Nomad), un
  par machine Linux, mêmes adresses que l'unité (127.0.0.1:9100 et meta.maillage_ip), collecteur systemd en plus.
- Rôle node_exporter : l'unité du paquet reste tant que le job ne sert pas sur la machine ; masquée seulement quand
  127.0.0.1:9100 répond, sinon relancée au même passage.
- Pannes connues : docs/erreurs_connues/node_exporter.md. Essai : Nomad 2.1.1 en mode dev, 678 séries servies.
