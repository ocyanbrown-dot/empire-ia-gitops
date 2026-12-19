### Nomad partout, étape 1 : hors Nomad, seulement le socle et les pièces maison (FOCUS point 3, [F-27], #239)

- Ocyan 19/12 03:38Z : « pourquoi TOUT TOUT TOUT n'est pas un job nomad? ». Règle [F-27] dans FOCUS.md, [R-23] dans
  RAPPELS.md ; inventaire des 3 machines classé A à E dans docs/NOMAD_PARTOUT.md (relevé du 18/12 23:05 ET).
- ci/regles/hors_nomad_exceptions.txt : deux catégories seulement, `socle` (agent Nomad, ansible-pull) et `maison`
  (avec l'issue du remplaçant). node_exporter, falcosidekick, AIDE, restic, tunnel, voie de Hermes et porte LiteLLM
  passent dans ci/regles/hors_nomad_reclasses.txt (lot et job cible), liste figée à 9 qui ne fait que descendre.
- Doc officielle de Nomad lue : `resources.cpu` est un poids, `cpu_hard_limit` n'existe que pour docker, raw_exec n'a
  aucune limite ; risque d'un seul serveur Nomad écrit.
- Aucun changement sur les machines : le test refuse seulement de nouveaux services hors Nomad.

### Nomad partout : bascule d'une unité vers son job Nomad, attente de 15 min (FOCUS point 3)

- Lu le 19/12 15:40Z : job netdata en Docker sur le VPS depuis 14:28Z, déploiement sain, et l'ancienne unité
  netdata.service encore mesurée par cAdvisor à côté. Les rôles netdata, falco et node_exporter attendaient le conteneur
  2 min avant de garder l'unité ; le passage root ne rejoue un rôle inchangé que toutes les 6 h. Attente portée à 15 min
  dans les trois, garde de classe bascule_attente (docs/CAPA.md), tests/test_bascule_attente.py.

### Nomad partout : 3 serveurs, étape 1 (Raft relâché, pare-feu du portable, alerte) (FOCUS point 3)

- Ocyan 19/12 04:39Z « Oui, ajoute un serveur nomade par appareil », 16:01Z « c'est inacceptable » au report. Mesuré le
  19/12 15:40Z : tour-VPS 26,8 ms en médiane, 35,4 ms au 99e centile ; la doc attend moins de 10 ms sans l'exiger, et
  relâche Raft par raft_multiplier (posé à 5). Pare-feu Hyper-V du portable ouvert à Raft et Serf, alerte
  NomadSansTolerance. L'inventaire passe à 3 serveurs dans l'étape 2, une fois les règles du portable posées.

### L'eau : plafond du VPS relevé à 55 % (FOCUS point 3)

- Ocyan 19/12 16:37Z : « okay donc on monte la limite permise a 55% pour le vps ». [F-29] et [R-26] ; source unique
  eau_plafonds_pct à {vps: 55, tour: 85, portable: 85} (réserve Nomad lue par lookup), règles et alertes de Prometheus
  (machine:plafond_cpu, EauVpsVaDepasser55), objectif de Sloth eau-vps-sous-55, sonde Gatus, eau_mesure.py, fiches de
  docs/SLO_MODULES.json. 55 % reste sous les 60 % où Hostinger vide les crédits CPU. Test plafond_vps_55, promtool vert.
