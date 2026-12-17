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
