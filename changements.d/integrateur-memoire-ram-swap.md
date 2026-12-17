## Intégration : RAM et swap mesurés à chaque passage de l'eau (coordinateur 17/12 20:12Z, point 3)

- roles/eau/files/eau_mesure.py : en plus du CPU et de la charge, lit node_memory_MemTotal/MemAvailable/SwapTotal/
  SwapFree de prometheus/node_exporter (collecteur meminfo, déjà en service sur chaque machine) dans la même lecture.
- Preuve : etat/eau.txt (ligne par machine : RAM % de N Gio, swap % de N Gio ou « aucun »), etat/eau.json et
  eau_historique.jsonl (clés ram et swap). Essai --tester étendu (RAM 25 %, swap 75 %, swap absent).
