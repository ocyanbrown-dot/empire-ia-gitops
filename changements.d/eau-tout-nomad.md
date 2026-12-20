## 20/12 00:40Z : session eau, l'exporteur officiel de Prefect en job Nomad sans machine imposée (FOCUS point 3)

- Ocyan 20/12 00:23Z : « Quand je dis tout sur Nomad, c'est tout. Parce que sinon, il peut pas y avoir un équilibre
  entre les machines. » Premier service converti : prometheus-prefect-exporter (unité systemd de la tour, docker run
  hors Nomad) devient nomad/jobs/prometheus-prefect-exporter.nomad.hcl (service Nomad « prefect », étiquette
  prometheus, adresse du maillage, VPS évité par son plafond). Prometheus le lit par nomad-services, toujours sous
  job="prefect" (preuves des fiches 19, 329, 348, 362) ; la cible fixe 127.0.0.1:9394 sort de verite.
- roles/prefect_serveur : l'ancienne unité n'est arrêtée, retirée puis masquée qu'une fois le job servi (mesures lues à
  l'adresse publiée par Nomad, 900 s d'attente au plus). hors_nomad_a_migrer descend à 14.
- Test : tests/test_exporteur_prefect_nomad.py (3 rouges sur main, verts après).
