### Preuve des agents passés en image Docker lue dans etat/nomad_lecture.txt (FOCUS point 3, #239)

- La lecture de Nomad écrit les groupes placés (docker ou binaire) et l'état des allocations des jobs node-exporter,
  falcosidekick et cadvisor, et le collecteur systemd de node_exporter sur chaque machine (Prometheus).
- Sert à prouver node-exporter en Docker sur le VPS et la tour avant de passer falcosidekick.
