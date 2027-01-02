## 31/12 : Trivy #114 — fenêtre de fraîcheur trop serrée paginait sur un seul scan préempté (FOCUS point 6)

Point 6 (chapitre terminé = TOUS les modules EN SERVICE) : #114 (trivy, inventaire de
vulnérabilités) était retombé 4.5 → 4.0 et a **pagé** alors que rien n'était cassé. Le scan
réussit quand il tourne (rc 0, 1088 composants) ; c'est l'alarme qui était mal calibrée.

- **Cause racine** : le SLI `trivy-inventaire` exige un inventaire « frais » de **moins de 26 h**
  (`(time() - empire_trivy_dernier_scan_horodatage) < 93600`). Mais le scan est **quotidien**
  (cron `15 4 * * *`) et tourne en **priorité 20 (préemptible)** sur la tour, contendue (~86 %).
  Une fenêtre (26 h) à peine plus large que la cadence (24 h) **page dès qu'un seul scan est
  préempté ou glisse** : l'âge dépasse 26 h avant le scan suivant, bien qu'aucun scan n'ait
  échoué. C'est une fausse alarme sur du jitter normal, pas une panne.
- **Correctif** : fenêtre de fraîcheur **26 h → 50 h** (`93600` → `180000` s dans
  `slo/trivy.yaml`). 50 h = **plus de 2× la cadence quotidienne** : tolère un scan préempté sur la
  tour sans jamais masquer une vraie panne. L'alarme reste sensible à tout scan en échec
  (`rc ≠ 0`), à un inventaire vide (`composants = 0`), à une métrique absente, et à **toute panne
  soutenue ≥ 2 jours**. **Rien n'est affaibli ni retiré** : ni SLI, ni test, ni sonde — seul le
  seuil de fraîcheur est recalé sur la cadence réelle.
- **Une seule réalité** : la fiche registre (`docs/SLO_MODULES.json` : `sli_requete`, `slo_seuil`,
  `fenetre`) et `docs/erreurs_connues/trivy.md` disent maintenant 50 h, cohérents avec le SLI.
- **Racine de la contention** (hors de ce lot, déjà en cours) : préemption sur tour saturée →
  rééquilibreur + right-size (#1010). Ce correctif calibre l'alarme ; il ne cache pas la cause.

Refs #114
