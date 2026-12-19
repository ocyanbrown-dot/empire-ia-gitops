# Erreurs connues : rôle verite (prometheus/prometheus, Alertmanager, blackbox_exporter, Sloth)

Base d'erreurs connues, [R-15]. Écrite le 19/12 avant de faire lire etat/garde_derive.txt à chaque passage par le
premier play de site.yml (lecture seule de l'API HTTP de Prometheus de la tour, rien d'autre ne change).

- Version figée : roles/verite/defaults/main.yml (prometheus_version 3.17.0, alertmanager_version, sloth_version)
- Lu le : 19/12 21:22 ET, par : session GitOps (Claude)
- Sources lues : gh api search/issues sur prometheus/prometheus, « "api/v1/rules" is:issue » (35 résultats, 8 titres
  lus). Titres seulement : à confirmer par la lecture des issues avant la prochaine montée de version.
- Mise à jour 19/12 03:00Z (session Claude, blackbox_exporter et Sloth en jobs Nomad, issue #21) : gh api
  search/issues sur hashicorp/nomad (« nomad_sd OR "service discovery" provider nomad check address is:open », 23 ;
  « docker network_mode host service address », 113, 8 titres ; « artifact executable permission file mode », 10 ;
  « static port "address already in use" raw_exec », 3), slok/sloth (« server », 17, 8 titres, #819 lue ; « "warm
  caches" OR hydrate », 0), prometheus/blackbox_exporter (« reload », 21, 8 titres), prometheus/prometheus (« nomad_sd »,
  1). Essais locaux : sloth v0.16.0 server sans Prometheus joignable, blackbox_exporter 0.30.0 --config.check sur la
  configuration rendue, promtool 3.17.0 check config avec nomad_sd_configs.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Prometheus injoignable depuis le VPS (tour éteinte, maillage coupé) | réseau | toutes | oui : la lecture part du VPS vers 100.64.0.2 | 3 | 3 | 1 | lecture en failed_when false, délai 15 s, écrit « NON MESURÉ », jamais inventé | tests/test_racine_tour_visible.py (rendu) | lecture du rôle |
| 2 | Règles d'alerte en cours de restauration : /api/v1/rules lent ou bloqué au démarrage de Prometheus | ActiveAlerts() bloqué pendant la restauration | corrigée avant 3.x | non : version 3.17.0 | 2 | 1 | 3 | délai 15 s sur la lecture | à écrire | #13136 (titre) |
| 3 | Rechargement raté d'un fichier de règles : config à moitié appliquée, sans retour en arrière | reloadConfig sans rollback | ouverte | oui si une règle Sloth générée est invalide | 4 | 2 | 4 | promtool check rules avant chargement (rôle verite) | à écrire | #20773 (titre) |
| 4 | Rapport garde_derive.txt périmé : écrit seulement quand le rôle verite rejoue | passage par rôles touchés seulement | notre code | oui : fichier daté du 18/12 16:44 ET lu le 19/12 21:15 ET | 4 | 5 | 4 | lu par le premier play de site.yml à chaque passage | tests/test_racine_tour_visible.py::test_verdict_de_l_eau_lu_a_chaque_passage | etat/garde_derive.txt |
| 5 | Sonde HTTP d'un service Nomad (provider nomad) lancée des centaines de fois plus souvent que son intervalle, de plus en plus avec l'âge de l'allocation | fuite des exécuteurs de sonde, liée à l'allocation | Nomad 2.1.1 (ouverte) | oui : nos clients sont en 2.1.1 | 3 | 4 | 4 | aucun bloc check dans verite-sloth et verite-blackbox : santé du déploiement par l'état des tâches (health_check task_states), preuve lue hors de Nomad par le play « Jobs Nomad » | tests/test_verite_nomad.py::test_aucune_sonde_nomad | #28813 (lue) |
| 6 | Artefact Nomad qui n'est pas une archive téléchargé sans droit d'exécution | go-getter garde le mode du fichier | toutes (ouverte) | oui si Sloth (binaire nu) passait par artifact + raw_exec | 4 | 5 | 2 | Sloth en pilote docker, image officielle ghcr.io/slok/sloth épinglée étiquette@sha256 | tests/test_verite_nomad.py::test_sloth_image_officielle_epinglee | #2676 (titre), #18441 (titre) |
| 7 | Service Nomad inscrit à une adresse inattendue (route par défaut au lieu du réseau voulu) | empreinte réseau sur l'interface de la route par défaut | toutes (ouverte) | oui : sans réglage, le VPS inscrirait son IP publique, sans pare-feu devant | 4 | 4 | 3 | meta.maillage_ip posée par le play « Jobs Nomad » (host_vars) ; Sloth écoute et s'inscrit là ; contrainte is_set | tests/test_verite_nomad.py::test_sloth_ecoute_sur_le_maillage | #17257 (titre), #12498 (titre) |
| 8 | sloth server s'arrête au démarrage si Prometheus ne répond pas (« could not warm caches ») | préchargement du cache sans nouvel essai | v0.16.0 (vu en essai local le 19/12) | oui : Sloth peut être placé sur le VPS, Prometheus est sur la tour | 2 | 2 | 2 | bloc restart (5 essais par 10 min, 15 s) ; Prometheus joint par le maillage (100.64.0.2:9095) | essai local consigné ici | essai local, aucune issue trouvée |
| 9 | sloth server panique avec --prometheus-header | carte nil dans kingpin | v0.16.0 (ouverte) | non : drapeau non utilisé (Prometheus sans authentification sur le maillage) | 2 | 1 | 1 | drapeau absent du job | à écrire | #819 (lue) |
| 10 | /-/reload de blackbox_exporter sans authentification | point d'entrée ouvert à qui joint le port | toutes (fermée, documentée) | non : écoute sur 127.0.0.1 de la tour seulement | 2 | 1 | 2 | --web.listen-address=127.0.0.1:9115 | tests/test_verite_nomad.py::test_blackbox_memes_adresses_pour_ses_lecteurs | #1638 (titre) |
| 11 | Deux allocations d'un même job qui se chevauchent pendant un remplacement (même port ou mêmes fichiers) | arrêt de l'ancienne et départ de la nouvelle non ordonnés | anciennes versions (fermée) | oui pour blackbox (port fixe 9115) ; et pour l'ancienne unité systemd pendant la bascule | 3 | 2 | 3 | port 9115 réservé dans Nomad (static) ; ancienne unité arrêtée juste avant « nomad job run », masquée quand le job sert, relancée sinon | tests/test_verite_nomad.py::test_bascule_arrete_avant_et_masque_apres | #10440 (titre) |
| 12 | Configuration de blackbox invalide posée, blackbox refuse de la relire | modèle mal rendu | toutes | oui : la config porte des valeurs lues sur le VPS | 3 | 2 | 3 | validate du modèle par blackbox_exporter --config.check ; relecture par /-/reload et --config.enable-auto-reload | tests/test_verite_nomad.py::test_blackbox_config_verifiee | lecture de --help 0.30.0, #1416 (titre) |
| 13 | Pilote docker absent ou en panne sur un client (Sloth jamais placé) | Docker arrêté, ou absent (portable Windows) | toutes | oui si Docker tombe sur la tour et le VPS | 3 | 2 | 2 | ancienne unité relancée par le play « Jobs Nomad » quand le job ne sert pas, jamais masquée avant la preuve | tests/test_verite_nomad.py::test_bascule_arrete_avant_et_masque_apres | lecture du rôle |
| 14 | L'exporteur officiel de Prefect ne dit rien des workers | prometheus-prefect-exporter 5.3.0 ne publie que flux, déploiements, pools et files (code lu : metrics/) | 5.3.0 | oui : l'alerte « worker hors Nomad » ne peut pas s'appuyer dessus | 3 | 5 | 2 | blackbox lit l'API officielle de Prefect (POST /work_pools/eau/workers/filter, workers en ligne) ; module prefect_workers_nomad, règles PrefectWorkerHorsNomad et PrefectWorkersIllisibles | outils/tests_prometheus/workers_prefect.yml | code de PrefectHQ/prometheus-prefect-exporter 5.3.0 |
| 15 | Motif de blackbox sans lookahead (RE2) | Go n'a pas de « (?!…) » | toutes | oui : « un nom qui ne finit pas par -nomad » s'écrit en alternatives | 2 | 3 | 3 | motif en alternatives, essayé en local sur blackbox_exporter 0.30.0 contre un serveur Prefect 3.9.8 (tour-1 : échec par motif ; tour-nomad : succès ; serveur muet : échec sans motif) | tests/test_prefect_reprises.py | essai local 19/12 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 | garde_derive.txt vieux de 4 h 30 | rapport dans gatus.yml, joué seulement si verite est touché | garde_derive.yml lu par le premier play, test ci-dessus |
