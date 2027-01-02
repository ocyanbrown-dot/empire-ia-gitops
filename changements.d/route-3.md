### Route naturelle, pièce 3 : canari-route durci contre les faux négatifs de blip réseau (issue #635, fiche 588)

- FOCUS point 3 (l'eau : tout ce qui tourne est un job Nomad et prend la même route, sans mur).
- Symptôme : `slo:sli_error{sloth_service="route-naturelle"}` montait à 0,2 et l'alerte page coupait la promotion
  4→5. En direct, le taux de fond est ~1 échec / 3 j ; le « 20 % » est l'artefact de fenêtre courte de Sloth
  (1 échec parmi ~5 passages récents).
- Cause racine (prouvée par corrélation) : l'unique échec sur 3 j (periodic-1798841820, portable4, exit 1 en 1 s)
  coïncide exactement (horodatage 1798841820) avec une perte transitoire de joignabilité du nœud (node-exporter de
  portable4 en up=0 sur ce seul point, sans redémarrage). Le `wget` point-dans-le-temps de la JWKS de la tour
  (`set -e`, sans retry) échouait pendant le blip, alors que Nomad avait bien livré le jeton signé et les variables
  de la passerelle : faux négatif (le réseau du nœud n'est pas l'invariant de la route naturelle).
- Écarté en direct : émetteur par-hôte (iss=http://100.64.0.2:4646 uniforme sur les 5 serveurs + jeton réel
  inspecté), décalage d'horloge (node_timex_offset_seconds≈0 partout), retard de réplication du keyring (kids JWKS
  identiques tour et chef).
- Correctif de câblage, sans baisser l'exigence : la récupération de la JWKS est retentée (5 essais bornés, -T 8,
  2 s) ; un échec persistant reste un échec, la signature, l'émetteur et l'audience restent vérifiés. Sur tout
  échec, l'étape en défaut est tracée sur stderr (trap) pour un diagnostic durable des prochains cas.
- Test : tests/test_route_naturelle.py (assertions du retry borné et de la trace) ; pannes connues :
  docs/erreurs_connues/nomad.md (ligne du 02/01).
