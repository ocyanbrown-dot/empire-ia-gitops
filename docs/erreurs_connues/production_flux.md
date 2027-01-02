# Erreurs connues : rôle production_flux (tâches cron de NousResearch/hermes-agent, flux Prefect « reel »)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant de mettre en pause heartbeat-ame et approfondissement (lot
squelette 9), avec les pannes déjà rencontrées par ce rôle les 17 et 18/12.

- Version figée : celle de Hermes installée sur le VPS (~/.hermes/hermes-agent) ; Prefect : rôle prefect_serveur.
- Lu le : 19/12 01:40 ET, par : session squelette (Claude)
- Sources lues :
  - ~/.hermes/cron/jobs.json du VPS (états paused, monitor_script, no_agent) et ~/empire-ia/logs/heartbeat.jsonl
  - issues : gh api search/issues « repo:NousResearch/hermes-agent "cron pause" OR "cron resume" is:issue » (283,
    6 titres lus). Titres seulement : à confirmer par la lecture des issues.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Une tâche cron mise en pause repart après un redémarrage de la passerelle | état de pause perdu au redémarrage | ouverte | oui : heartbeat-ame et approfondissement doivent rester en pause | 3 | 3 | 3 | la pause est rejouée à chaque passage (tâches encore actives relues dans jobs.json, puis hermes cron pause) | tests/test_alertes_hermes.py::test_battements_remplaces_par_la_route_en_pause | #145596 (titre) |
| 2 | Une tâche en pause garde sa sonde Gatus « battements », qui passe au rouge | la sonde attend un pointage que la tâche ne fait plus | notre installation | oui : battements/heartbeat-ame ira au rouge (comme strangler-executeur au lot 5) | 2 | 5 | 1 | dit dans le rapport ; sondes orphelines suivies par l'issue #153 | à écrire | issue #153 |
| 3 | Une tâche cron sans script trouvé échoue à chaque passage | script retiré par zéro maison | notre installation | oui : audit-doctrine-integrite (17/12) | 2 | 3 | 2 | tâche mise en pause, pas relancée sans script | à écrire | jobs.json 17/12 |
| 4 | Le battement réveillé à chaque passage malgré sa garde | garde maison toujours vraie (« file vide ») | notre code | oui jusqu'au 17/12 | 3 | 4 | 3 | remplacé par une alerte nouvelle d'Alertmanager (lot 8) puis tâche en pause (lot 9) | tests/test_alertes_hermes.py | heartbeat.jsonl |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 | 11 passages du modèle en même temps au premier envoi d'Alertmanager | un groupe par alerte et machine | lot 8b : un seul groupe (verificateur), tests/test_alertes_hermes.py |
| 19/12 | — (retrait) | gate_heartbeat.sh et approfondissement_sujet.sh remplacés par la route « alertes » | scripts retirés du dépôt et du VPS (production_flux_scripts_retires), tests/test_alertes_hermes.py::test_pieces_maison_remplacees_retirees |
| 19/12 | squelette.txt écrit « Langfuse 0 » chaque jour, 0 groupe répété vu dans Langfuse | squelette.py et appels_repetes.py lisaient l'ancienne table ClickHouse « observations », que Langfuse v4 (events_only) n'écrit plus | lecture par l'API officielle Observations v2 (/api/public/v2/observations), clés du projet lues dans passage-langfuse.env ; ligne « porte du jour par appelant » ajoutée, tests/test_langfuse_v4_lecture.py |
| 19/12 | squelette.txt « NON LU : Langfuse injoignable : RemoteDisconnected » (02:34 ET), lecture coupée en cours | connexion fermée par le tunnel ou Langfuse pendant la pagination | un 2e essai par page, puis la cause dit la page et le nombre de générations lues avant ; squelette.txt dit aussi qui remplit Langfuse (par nom), tests/test_traces_hermes_langfuse.py |
| 20/12 | Module 104 à DÉCIDÉ : etat/appels_repetes.json jamais écrit, sonde reel-appels-repetes absente de Gatus | appels_repetes.py marchait à la main mais rien ne le lançait (aucune tâche cron, aucun déploiement Prefect) | déploiement « appels-repetes » du prefect.yaml officiel (file vps, 30 min, worker job Nomad), objectif Sloth appels-repetes-rapport sur l'exporteur de Prefect, issue #632, tests/test_appels_repetes_prefect.py |
| 24/12 | sondes reel-appels-repetes et bertopic-groupes rouges par intermittence, « Langfuse HTTP 422 » | page de 1 000 générations avec leurs entrées : ClickHouse de la tour (plafond 1,32 GiB) tue la requête, Langfuse répond 422 | page coupée en deux sur un 422, jusqu'à 125, tests/test_langfuse_422_page_reduite.py (#793) |
| 30/12 | Module 104 descendu de 5 à 4.5 sans panne : aucun flux appels-repetes fini pendant 78 min (00:47Z à 02:05Z) | « interval » sans « anchor_date » : Prefect ancre l'horaire à l'heure du déploiement, donc chaque « prefect deploy --all » repousse le passage suivant de 30 min (documentation Prefect, Schedule fields) | ancre fixe à :12 et :42, tests/test_prefect_yaml_ancre_fixe.py (#921) |
| 30/12 | passages GitOps de 1 384 s et 1 057 s sur #916 et #918, SloBudgetAnsiblePullPassage en feu | le passage attend squelette.py (7 jours de Langfuse, 484 s mesurées le 29/12), dont le résultat est ignoré et que Hermes refait chaque heure | compte refait par le passage seulement s'il manque ou a plus de 3 h, tests/test_squelette_hors_passage.py (#876) |
| 02/01 | sonde departs-en-retard rouge (03:36Z) : six passages Prefect attendent derrière appels-repetes, qui tient la seule place du worker du VPS près de 30 min | 7 jours de générations Langfuse relus à chaque passage, environ 10 min et parfois plus que la limite de 900 s ; la relance repartait de zéro | générations déjà lues gardées dans etat/appels_repetes_generations.json, 6 h relues, reprise par tranche d'un jour, tests/test_appels_repetes_reprise.py (#728) |
