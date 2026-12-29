## Détection de dérive Nomad : ne plus crier au loup sur une modif en place fantôme — FOCUS point 6

Refs #872

Le relevé `derive-nomad` (fil 3 MAPE-K) classait en « dérive » tout job dont `nomad job plan` affichait un
marqueur `+/-` en tête. Or Nomad affiche en permanence une « modif en place » fantôme pour certains jobs sains
(gatus, gatus-fonctions, graphiti, ntfy) : les en-têtes `+/- Job` / `+/- Task Group` apparaissent mais AUCUN champ
ne change, même en `-verbose` (aucune ligne `=>`, aucun `+`/`-` de feuille). Résultat : `empire_nomad_derive_total`
restait coincé à 4 et l'alerte `NomadSpecDerive` (dérive > 0 pendant 20 min) aurait pagé sans fin sur du vide.

Correctif : ne compter une dérive que si le corps du plan (avant « Scheduler dry-run: ») contient un VRAI changement
de feuille — une ligne avec `=>` (valeur modifiée) ou commençant par `+ ` / `- ` (champ ajouté/retiré). Les en-têtes
`+/-` seuls ne matchent plus (après le `+` vient un `/`, pas une espace). La vraie dérive (image, ressources, env,
bloc ajouté/retiré) reste détectée ; la modif en place fantôme ne l'est plus. Vérifié en direct : ntfy et graphiti
affichent `(1 in-place update)` sans aucune feuille modifiée en `-verbose`.
