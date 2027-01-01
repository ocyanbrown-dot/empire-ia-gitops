# Erreurs connues : rôle aide_resserre (aide)

Base d'erreurs connues, [R-15]. Écrite le 01/01 avant le correctif du rôle aide_resserre (PR #1066, issue #1064).
Sources lues : docs/erreurs_connues/bpftune.md (ligne 8 — même racine de dérive de propriétaires), issues #706 et #330,
diagnostic live VPS (dailyaidecheck.service, User=_aide uid 987, /run/aide = LOCKBASE/TMPBASE).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | /run/aide (tmpfs) disparaît au redémarrage et systemd-tmpfiles refuse de le recréer (« unsafe path transition ») → dailyaidecheck.service échoue et la preuve preuve-aide-rapport passe au rouge | /run est un tmpfs vidé à chaque reboot ; la dérive des propriétaires de / (#706/#330, archive bpftune extraite sous godadmin) fait refuser à systemd-tmpfiles la re-création de /run/aide | toutes, après un reboot de l'hôte portant la dérive de propriétaires | oui : VPS, aide en échec le 30/12 07:24Z (même racine que bpftune ligne 8) | 4 | 4 | 4 | drop-in systemd 50-empire-ia-rundir.conf : 3 ExecStartPre=+ (root) mkdir -p /run/aide ; chown _aide:_aide ; chmod 0700, avant chaque passage, sans passer par systemd-tmpfiles ; daemon_reload sur changement | battement Gatus preuve-aide-rapport (résultat=success + fraîcheur<30h) vérifié après reboot | notre installation ; docs/erreurs_connues/bpftune.md ligne 8 ; issues #706 et #330 |
