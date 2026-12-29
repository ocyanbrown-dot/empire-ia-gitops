## Dépôt == live : adopter le live dans les specs Nomad dérivées (FOCUS point 3)

Trois jobs Nomad avaient dérivé : le dépôt portait de vieilles valeurs sur-dimensionnées,
le live tournait déjà avec les bonnes valeurs right-sizées. On adopte le live dans le dépôt
pour que la réconciliation GitOps ne puisse plus jamais ré-écraser le live avec du périmé.
C'est la porte d'entrée de la méthode « dry-run jusqu'à zéro écart » : tant que live ≠ dépôt,
ce n'est pas fini.

- **honcho** : retrait du side-car `ollama` embarqué (remplacé par la porte d'embeddings
  répartie), du port statique `11434` et de l'image devenue inutilisée ; `extra_hosts ollama`
  repointé `127.0.0.1` → `100.64.0.4` ; réservations right-sizées sur le live (6 tâches → 5).
- **graphiti** : `falkordb` et `graphiti-mcp` right-sizés sur le live (falkordb cpu 1000→80,
  mcp cpu 500→80), `cpu_hard_limit` passé à `false` comme en live.
- **stackstorm** : 16 tâches right-sizées sur le live (CPU réservé 2220 → ~1452 MHz).

Preuve (dry-run, le live n'est PAS touché par cette PR — seul le dépôt rejoint le live) :
`nomad job plan` sur chacun = **aucun écart réel**. honcho et stackstorm rendent « 1 ignore »
(aucune ligne `+/-`), graphiti rend un « in-place » à corps vide (canonicalisation serveur
`null==0` sur `Resources.Cores`/`DiskMB`, zéro champ réel modifié).

Refs #723
