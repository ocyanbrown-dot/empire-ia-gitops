## 17/12 22:45Z : modules, ansible-pull (16) mesuré à chaque passage, objectif slo-ansible-pull, FOCUS point 6
- delais.py (déjà listé dans ci/regles/pieces_depot.txt) écrit à chaque passage, même sans nouveau commit, le code de
  sortie donné par systemd ($EXIT_STATUS) et l'heure du dernier passage réussi, lus par node_exporter (textfile).
- slo/ansible-pull.yaml : 99 % du temps, le dernier passage réussi du VPS a moins de 35 min ; Gatus slo-ansible-pull.
- Alertes GitopsDernierPassageEnEchec et GitopsAucunPassageReussi35min vers ntfy (règle d'Ocyan du 16/12 20:36).
- Fiche 16 : sonde_slo slo-ansible-pull, objectif et mission alignés sur ce qui est mesuré (complet ou rapide).

## 17/12 22:25Z : modules, Prefect Automations (348) annoncent chaque échec ou retard sur ntfy, FOCUS point 6
- Fonction intégrée de Prefect : bloc officiel CustomWebhookNotificationBlock vers ntfy (tunnel ntfy-vers-tour) et deux
  automatisations, échecs, plantages, délais dépassés et retards vers le sujet d'Ocyan, flux témoin vers un sujet à part.
- Flux témoin temoin-echec (canari_prefect.py, file tour, toutes les heures) ; blackbox_exporter relit son sujet ntfy.
- Nouvelle pièce roles/verite/files/automations_prefect.py : aucun module officiel n'enregistre blocs et automatisations
  de façon idempotente à partir d'Ansible ; c'est le SDK officiel de Prefect, appelé seulement. Essai local du 17/12
  22:05Z : échec annoncé en 0,1 s, témoin routé sur son sujet, deuxième passage sans doublon.
- Fiche 348 : sonde_slo slo-prefect-automations, sonde_canari canari-prefect-automation.
- Cause de canari-langfuse rouge (même PR) : depuis le 17/12 21:17Z le VPS saute le play de la tour quand la tour
  s'applique elle-même ; verite n'avait plus les clés ni le dossier de Langfuse (diag 21:59Z : « non trouvé »).
  La découverte en lecture seule passe dans roles/langfuse_tour/tasks/decouverte.yml, jouée aussi avant verite.

## 17/12 22:00Z : modules, fraîcheur de la jauge quota (26) mesurée par Prometheus, FOCUS point 6
- slo/jauge-quota.yaml : part du temps où Gatus a reçu au moins 2 relevés de la jauge Ghost en 5 min (cible 99 %).
- Canari : battement Gatus canari-jauge-figee jamais poussé (jauge figée injectée), que Gatus doit marquer périmé.
- Fiche 26 : sonde_slo slo-jauge-quota, sonde_canari canari-jauge-quota.

## 17/12 21:55Z : modules, canari Langfuse par la voie OpenTelemetry, FOCUS point 6
- Mesure du 21:37Z : aucune file « ingestion », les traces passent par otel_ingestion (23 tâches terminées/h).
- Le canari envoie une trace OTLP JSON à /api/public/otel/v1/traces, attend 200, puis le compteur otel_ingestion.

## 17/12 21:35Z : modules, OpenSLO 355 mesuré en direct par Gatus slo-openslo, FOCUS point 6
- OpenSLO 355 avait une fiche complète mais aucun SLO branché (vérificateur : la CI, que la charte n'accepte pas au
  niveau 5). Nouveau slo/openslo.yaml : part des fichiers slo/*.yaml du dépôt dont les règles Sloth sont chargées dans
  Prometheus (services distincts de sloth_slo_info sur empire:openslo_fichiers:total, nombre de fichiers posé à chaque
  passage par le rôle verite). Un objectif écrit mais pas chargé fait passer Gatus slo-openslo au rouge. Fiche 355 mise
  à jour (sonde_slo slo-openslo, vérificateur Gatus).

## 17/12 21:15Z : modules, ntfy de la tour par un tunnel autossh, SLO Langfuse sur ses vraies files, FOCUS point 6
- Mesuré le 17/12 20:47Z (etat/diag_ntfy_tour.txt) : depuis la tour, l'adresse publique du VPS ne répond pas (443 et
  22) et, par le maillage, Traefik ne présente que son certificat par défaut. Le canari ntfy, la santé de ntfy et
  Alertmanager de la tour passent maintenant par le tunnel autossh ntfy-vers-tour (tour 127.0.0.1:18081 vers
  l'adresse locale de ntfy, NTFY_LOCAL, celle que Gatus sonde déjà). Sert ntfy 74 et Alertmanager 358.
- Mesuré le 17/12 20:47Z (etat/diag_langfuse_tour.txt) : le web Langfuse est publié sur 127.0.0.1:3100 et les vraies
  traces passent par la file otel_ingestion ; la file ingestion n'a encore rien traité. Le SLO de Langfuse 34 compte
  maintenant ingestion et otel_ingestion (fiche et slo/langfuse.yaml), le canari reste sur l'API publique (file
  ingestion). statsd_exporter 363 attend ce même canari.

## 17/12 20:20Z : modules, canari Langfuse vers le port réel du web, diagnostics ntfy précisés, FOCUS point 6
- Mesuré depuis la tour le 17/12 20:13Z : les clés du projet Langfuse sont présentes, mais le canari reçoit 404 sur
  http://127.0.0.1:3000. Son adresse est maintenant lue sur le port publié du conteneur langfuse-web.
- ntfy : l'adresse publique du VPS ne répond pas depuis la tour (443 et 22), alors qu'Internet et le maillage répondent.
  La raison de l'échec de ntfy par le maillage est maintenant écrite dans etat/diag_ntfy_tour.txt avant de changer la
  route. Les lignes du journal d'Alertmanager sont écrites une par ligne.
- Déjà fusionné sur cette branche : Prefect 19, worker tour 20 et prometheus-prefect-exporter 362 mesurés EN SERVICE
  au passage de 14:27 HE (vrai_compte.txt).
