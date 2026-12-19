### Latence tour vers portable et CPU par service du VPS lus par Prometheus (FOCUS point 3 et 5, #239, #19)

- Prometheus sonde aussi le portable en ICMP (icmp_maillage) : latence lue avant d'ajouter des serveurs Nomad.
- etat/nomad_lecture.txt écrit le CPU par unité systemd du VPS lu par cAdvisor, à comparer au relevé de eau_cause.py
  (pièce maison) avant son retrait.
