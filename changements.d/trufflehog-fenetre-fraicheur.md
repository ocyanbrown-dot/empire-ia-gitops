## 01/01 : TruffleHog (#276) — fenêtre de fraîcheur 26 h → 50 h, fin des fausses pages (FOCUS point 6)

Le SLO `trufflehog-travail` pageait (`SloBudgetTrufflehogTravail`, sévérité page) : le relevé du VPS était figé à
~27 h. Cause racine vérifiée en direct : le scan (job Nomad sysbatch périodique, 04:15, priorité basse 20,
**préemptible**) a été manqué/non placé sur le **VPS saturé** le 01/01, et la fenêtre de fraîcheur du SLI valait
**26 h** (≈ la cadence de 24 h) — un seul scan manqué suffisait donc à PAGER.

C'est exactement la classe de défaut corrigée pour Trivy (#114, « fenêtre > cadence ») et jamais portée sur son frère
TruffleHog. Correctif : porter la fenêtre à **50 h (180000 s)**, comme Trivy.

- `slo/trufflehog.yaml` : `< bool 93600` → `< bool 180000` ; description et commentaire mis à jour (26 h → 50 h +
  rationale #114).

**RIEN n'est affaibli** : le SLI alarme toujours sur un scan en échec (`rc ≠ 0`) et sur une série absente (objectif
illisible) ; 50 h (> 2× la cadence) n'alarme plus que sur un échec **soutenu** (≥ 2 jours sans passage frais) = un vrai
problème. Cela ramène le module 276 de 4 (flapping par fausse page) vers EN SERVICE sans masquer une vraie panne.

La cause de fond — le VPS saturé qui manque parfois son scan — est un problème de CAPACITÉ/CPU traité ailleurs
(right-size des réservations, #880/#746/#17). Réversible : une seule constante de seuil ; Prometheus relit seul ses règles.

Refs #890, #312
