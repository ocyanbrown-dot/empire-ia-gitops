## 01/01 17:53Z : fleet aide-46, /run/aide recréé en root avant chaque passage d'aide (FOCUS point 6)

- Cause racine : `/run/aide` est sur tmpfs et disparaît au redémarrage. Quand les propriétaires de `/` ont dérivé
  (archive bpftune extraite à la racine, #706/#330), `systemd-tmpfiles` refuse de le recréer (« unsafe path
  transition ») ; `dailyaidecheck.service` échoue alors « ERR: /run/aide does not exist » (alerte
  `SloBudgetAideTravail` du 30/12), le battement `preuve-aide-rapport` passe au rouge et le module #46 ne tient
  plus son palier EN SERVICE.
- Correctif (rôle `aide_resserre`) : nouveau drop-in `50-empire-ia-rundir.conf` avec trois `ExecStartPre=+` (en
  root, car le service tourne en `User=_aide`) qui recréent `/run/aide` (`mkdir -p` + `chown _aide:_aide` +
  `chmod 0700`) AVANT chaque passage, sans passer par `systemd-tmpfiles`. La preuve aide redevient verte
  durablement, reboot compris, quel que soit l'état de tmpfiles.
- Fix étroit : jamais de `chown` sur `/` (la dérive de propriétaires est réparée à part par #706). `daemon_reload`
  déclenché quand le drop-in change. Refs #1064.
