## 31/12 : Trivy #114 — fiche registre alignée sur 50 h (une seule réalité) (FOCUS point 4)

Point 4 (la charte des statuts / une seule réalité) : après le correctif #1015 (fenêtre de
fraîcheur du SLI `trivy-inventaire` 26 h → 50 h), la fiche registre de #114 restait **incohérente
avec elle-même** — `sli_requete`/`slo_seuil`/`fenetre` disaient 50 h, mais trois champs de la même
fiche disaient encore 26 h. Un module EN SERVICE (point 6) doit avoir une fiche qui dit **un seul
nombre**.

- **Trou** : dans `docs/SLO_MODULES.json`, fiche #114 — `question_live` (« … inventaire Trivy de
  moins de 26 h ? ») et les deux preuves d'échelon `preuve.demarre` / `preuve.repond`
  (`count(… < 93600)`) contredisaient la prose déjà passée à 50 h. Ces preuves génèrent les règles
  `empire:preuve:ok` (via `roles/verite/templates/regles_niveaux.yml.j2`) ; elles restaient donc
  calées sur 26 h alors que le SLO tolère désormais 50 h — un échelon bas **plus strict** que le
  sommet de l'échelle, en plus d'une fiche qui se contredit.
- **Correctif** : les trois champs passent à **50 h** (`93600` → `180000` s dans les deux promql ;
  « 26 h » → « 50 h » dans `question_live`). Toute la fiche parle maintenant d'une seule fenêtre de
  fraîcheur, cohérente avec `slo/trivy.yaml` et avec `docs/erreurs_connues/trivy.md`.
- **Rien d'affaibli** : `demarre`/`repond` sont des `count(… ) >= 1` (« au moins une machine a un
  inventaire frais ») — passer leur seuil de 26 h à 50 h ne peut que les rendre **plus robustes**,
  jamais faussement rouges, et le vrai signal métier reste le SLO `travail` (budget Sloth).
  Aucune contrainte de placement touchée ([F-25] respecté), aucun test ni SLI retiré.

#114 est remonté 4.0 → 4.5 (PROBATION) dès la régénération des règles sloth ; ce lot garantit que
sa fiche est vraie au moment où il atteint 5 (EN SERVICE).

Refs #114
