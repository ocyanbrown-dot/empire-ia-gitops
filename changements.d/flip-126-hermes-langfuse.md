## 29/12 : #126 plugin-hermes-langfuse — fiche honnête, flip 4 → 4.5 (FOCUS point 6)

Refs #476.

Le module 126 est bloqué à 4.0 par un seul détail : son `sli_requete` commençait encore par « sonde à poser », ce
que le moteur de niveau traite comme une fiche incomplète (plafond RÉPOND). Or la sonde EXISTE et est RÉELLE : le
battement Gatus `traces-hermes-langfuse` n'est poussé par `preuve_passage.py` (rôle passage_litellm, `juger_hermes`)
que si l'API Observations de Langfuse montre ≥1 génération réelle du plugin de Hermes dans l'heure — ce n'est pas un
ping de vivant. Vérifié EN DIRECT : `slo:sli_error:ratio_rate1h{sloth_slo="hermes-langfuse-traces"}=0`, canari
`traces-hermes-langfuse` vert, aucune alerte page.

On corrige donc la PROSE périmée du champ `sli_requete` (fiche uniquement) pour décrire la sonde réelle. Ce n'est PAS
du câblage : la sonde n'est pas inventée, elle est vérifiée verte ; on cesse de SOUS-déclarer un module qui travaille.
Effet attendu : la chaîne 5 s'émet, niveau = min(4.5t, 5c) = 4.5 PROBATION (le budget 30 j est négatif à −20,8 donc
pas 5 ; il montera seul quand le budget se reconstituera). Hermes/GLM non touchés (édition de fiche seule).

Comportement inchangé côté code : seul `docs/SLO_MODULES.json` change (aucun fichier sous roles/*/files,
roles/*/templates, outils/ ou ci/), donc pas de preuve rouge/vert exigée (F-16).
