### falcosidekick désactivé et arrêté, jamais masqué (FOCUS point 3, [F-27], [R-20], #239)

- Passage root du VPS en échec le 19/12 07:44Z (etat/resume_gitops_racine_vps.txt) : systemd refuse de masquer
  falcosidekick.service, que le rôle falco pose dans /etc/systemd/system. Le play s'arrêtait avant node_exporter.
- Rôle falco : l'unité est désactivée et arrêtée quand le job Nomad sert.
- Garde de classe masque_unite_posee (ci/regles/regles.py, docs/CAPA.md) : aucun rôle ne masque une unité qu'il pose.
