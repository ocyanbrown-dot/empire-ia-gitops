### Unites systemd de l'utilisateur rendues visibles dans Prometheus (FOCUS point 6, [F-06]/[F-27]/[F-19], Refs #1126)

Mesure (Prometheus de la tour, 01/01) : le collecteur systemd de node_exporter est deja actif et peuple sur les 7 noeuds
(node_scrape_collector_success{collector="systemd"}=1 partout, ~10 530 series node_systemd_unit_state, ~152
node_systemd_timer_last_trigger_seconds). Les unites de scope SYSTEME sont visibles : empire-gitops-racine.timer,
empire-crowdsec-canari.timer, empire-falco-bilan.timer, etc.

Trou reel : node_exporter ne lit que le bus systemd SYSTEME (DBUS_SYSTEM_BUS_ADDRESS vers /host/run/dbus). Les unites de
scope UTILISATEUR (~/.config/systemd/user) sont donc absentes de node_systemd_unit_state : restic-sauvegarde.timer /
.service (sauvegarde de la tour, role restic_sauvegarde, explicitement « utilisateur seulement, aucun sudo »),
empire-gitops-tour, empire-battements-tour, empire-gitops, empire-gitops-rapide, empire-battements (reconciliateurs user).

- roles/ansible_pull/files/delais.py : en plus des delais GitOps, ecrit node_user_systemd_unit_state et
  node_user_systemd_timer_last_trigger_seconds (etiquette scope="user") pour les unites systemctl --user, dans le fichier
  textfile empire_unites_user.prom. delais.py tourne deja chaque minute sur la tour et le VPS et ecrit deja dans le
  collecteur textfile de node_exporter. Lecture injectable, degrade proprement ([], {}) si systemctl --user est injoignable.
- roles/node_exporter : empire_unites_user.prom touche pour l'utilisateur (dossier a root, fichier a l'utilisateur),
  comme empire_gitops.prom et empire_gitleaks.prom.
- La sauvegarde restic reste par ailleurs suivie (elle n'etait pas invisible) par la sonde Gatus sauvegarde-restic (26 h)
  et le SLO slo-restic, tous deux au vert.
- Pannes connues : docs/erreurs_connues/node_exporter.md (unites user hors du bus systeme), docs/erreurs_connues/ansible_pull.md.
- Preuve [F-16] : tests/test_unites_user.py (rouge sur main : fonctions absentes ; vert sur la tete).
