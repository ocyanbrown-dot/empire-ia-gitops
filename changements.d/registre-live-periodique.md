### Registre LIVE en job Nomad périodique : la vérité s'écrit toute seule — FOCUS point 6 (modules EN SERVICE selon la charte)

- Besoin (Ocyan 24/12) : « l'état live et réel, pas écrit par personne = vérité pure » ; la source unique doit exister
  pour de bon et être autonome, sans qu'aucun humain ni agent n'écrive l'état.
- Mesuré avant : `outils/registre_live.py` (fusionné en #767) interroge `empire:module:niveau` sur Prometheus et rend
  une projection Markdown en lecture seule, mais rien ne le relançait — il fallait l'exécuter à la main.
- Fait : `nomad/jobs/registre-live.nomad.hcl`, job `batch` `periodic` (cron `*/15 * * * *`, `prohibit_overlap`),
  épinglé à la tour (seule à tenir le checkout gitops source du script et Prometheus local). raw_exec en `godadmin`,
  écriture atomique (.tmp puis mv) de `~/travail/relais/REGISTRE_LIVE.md`. Personne n'écrit ce fichier : seul le job
  le régénère, à partir du live. Si une ligne est fausse, c'est le système qui l'est, pas la note.
- Preuve live : premier tir forcé (`nomad job periodic force`) → alloc sur la tour, exit 0, fichier de 216 modules
  horodaté généré (en-tête « GÉNÉRÉ, NE PAS ÉDITER »). Prochain tir automatique au quart d'heure suivant.
- Comportement inchangé : le job n'exécute que `registre_live.py`, dont le comportement est déjà couvert par
  `tests/test_registre_live.py` (fonction pure `rendre`) ; ce changement n'ajoute qu'un fichier de job Nomad.
