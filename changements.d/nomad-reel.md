## Réservations Nomad au réel : relayeur (cœur exclusif → part partagée) + porte-litellm 1000→600, SLO placement réparé — FOCUS point 3

Le SLO `nomad-placement` (module #42) brûlait rouge : 3 allocations en attente de place (`queued`) depuis 5 h à
1 j 18 h, alors que l'usage CPU **réel** des nœuds est bas (tour 73 %, VPS 50 %). Les nœuds saturaient en
**réservation**, pas en usage : un job se place par sa réservation déclarée, pas par son usage réel. Faire dire la
vérité à la réservation = une seule source par mesure ([F-26]).

Mesuré sur Prometheus (pic 3 jours, `nomad_client_allocs_cpu_total_ticks`) :

- `relayeur` (relais des sessions, #670) réservait un **cœur exclusif** (`cores = 1`, cpuset) pour relancer une
  session headless. La tour n'a que 4 cœurs et `claude-rc` en tient déjà un en cpuset → aucun second cœur exclusif
  libre → l'unique lancement restait `pending` 1 j 18 h (jamais placé une seule fois). Passé en **part partagée
  `cpu = 2000`**, sans `cpu_hard_limit` : la session relancée burste sur le CPU libre de la tour (usage réel bas)
  tout en gardant une part garantie confortable. Elle se place.
- `porte-litellm` : pic réel **384 MHz**, p95 **44**, réservait **1000** (la moitié de la tranche Nomad du VPS, 2200).
  Ramené à **600** (plafond dur `cpu_hard_limit` > pic réel → aucune fonction perdue, la porte n'est jamais bridée
  sous son pic). Rend 400 MHz de la tranche VPS → les canaris du VPS (deepeval) retrouvent leur place.

Les deux lancements morts qui bloquaient aussi le budget (`canari-deepeval/periodic-…` périmé 5 h, parent sain ;
`backstage-image` one-shot périmé 1 j 18 h alors que `backstage` tourne déjà en v49, sain) ont été arrêtés hors dépôt
(`nomad job stop`). Rien n'est affaibli : aucun SLI, aucun test, aucune contrainte de données touchée.

Validé : `nomad job validate` rc 0 sur les deux jobs ; `regles.py verifier` OK (64 identifiants, 5 avertissements
« sans test » préexistants). Sert [F-03] (l'eau = Nomad, répartition de charge, plafonds [F-18]).

Refs #967
