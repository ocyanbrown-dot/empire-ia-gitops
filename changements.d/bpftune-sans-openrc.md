### bpftune : script OpenRC de l'archive écarté, passage root du VPS débloqué (FOCUS point 3, #239, #121)

- Passage root du VPS du 19/12 08:07Z en échec : update-rc.d refuse /etc/init.d/bpftune, script OpenRC que la cible
  install officielle de oracle/bpftune pose. Le rôle ne l'extrait plus et retire celui déjà posé ; l'unité systemd de
  l'archive démarre bpftune.
