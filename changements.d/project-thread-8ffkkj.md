## 17/12 20:20Z : modules, canari Langfuse vers le port réel du web, diagnostics ntfy précisés, FOCUS point 6
- Mesuré depuis la tour le 17/12 20:13Z : les clés du projet Langfuse sont présentes, mais le canari reçoit 404 sur
  http://127.0.0.1:3000. Son adresse est maintenant lue sur le port publié du conteneur langfuse-web.
- ntfy : l'adresse publique du VPS ne répond pas depuis la tour (443 et 22), alors qu'Internet et le maillage répondent.
  La raison de l'échec de ntfy par le maillage est maintenant écrite dans etat/diag_ntfy_tour.txt avant de changer la
  route. Les lignes du journal d'Alertmanager sont écrites une par ligne.
- Déjà fusionné sur cette branche : Prefect 19, worker tour 20 et prometheus-prefect-exporter 362 mesurés EN SERVICE
  au passage de 14:27 HE (vrai_compte.txt).
