### Intégration : chaque module installé a sa version figée là où Renovate la voit (issue #21, FOCUS point 6)

- Renovate voit maintenant 46 des 47 modules installés par les rôles et les jobs Nomad (34 avant). Tableau complet et
  compte : docs/RENOVATE_COUVERTURE.md.
- Versions passées dans une variable annotée « # renovate: » : trufflehog, litestream et restic (outils_utilisateur),
  Mitogen (VPS et tour), nomad-autoscaler (locals du job Nomad). Images corrigées : FalkorDB (commentaire qui cachait la
  ligne), HolmesGPT (nom de l'image dans la valeur), statsd-exporter et exporteur de Prefect (empreinte dans la même
  valeur que l'étiquette). Aucune de ces versions ne change.
- Deux versions figées pour la première fois : Tailscale du portable (« latest » devient 1.106.6, posé seulement s'il
  manque) et claude-code-router (3.1.6, rôle éteint).
- Une somme SHA-256 écrite en dur a sa variable <outil>_sha256_version : une PR de Renovate qui monte la version sans
  relire la somme officielle reste rouge (tests/test_renovate_couverture.py).
- Reste à faire : falcosidekick (dernière 2.x lue par amorcage/lot9b.sh, à figer à la version lue sur la machine), et
  les modules posés par l'amorçage (agentgateway, honcho-ai, gitleaks).
- docs/erreurs_connues/ écrit pour les 8 rôles touchés qui n'en avaient pas ([R-15]).
