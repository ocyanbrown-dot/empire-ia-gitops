# Erreurs connues : rôle graphiti_tour (getzep/graphiti mcp_server, FalkorDB)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) : un commentaire placé entre la ligne
« # renovate: » de FalkorDB et sa valeur cachait FalkorDB à Renovate. Le commentaire est monté au-dessus ; la version
ne change pas (v4.24.1, même empreinte).

- Version figée : roles/graphiti_tour/defaults/main.yml (graphiti_tour_image_mcp, graphiti_tour_image_falkordb)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : etat/graphiti_cause.txt (cité dans le rôle) ; PR 87 ; renovate.json (règle des images qui gardent des
  données).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | FalkorDB 6.x ne relit pas le volume écrit par 4.x (« effects buffer is version 2, this build reads 3 ») | format des effets du graphe | 4.x vers 6.x | oui, vécu le 17/12 (PR 73, retour PR 87) | 5 | 4 | 3 | montée de FalkorDB approuvée à la main seulement (renovate.json, images qui gardent des données) ; migration du volume avant | à écrire | etat/graphiti_cause.txt |
| 2 | FalkorDB invisible pour Renovate | commentaire entre « # renovate: » et la valeur | avant le 19/12 | oui, corrigé ici | 3 | 5 | 5 | ligne « # renovate: » juste au-dessus de la valeur | tests/test_renovate_couverture.py | notre installation |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
