### Cause des échecs des agents lue dans Nomad (FOCUS point 3, #239)

- etat/nomad_lecture.txt écrit, pour node-exporter, falcosidekick et cadvisor, les événements de la dernière allocation
  en échec de chaque groupe et les erreurs du journal de chaque allocation en marche.
- Sert à lire la cause (jamais la supposer) de l'échec du groupe docker de node-exporter sur la tour et du collecteur
  systemd à 0 sur le VPS (lecture du 19/12 10:03Z).
