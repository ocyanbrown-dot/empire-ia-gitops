### Intégration : barrière d'équivalence modèle→code DeepEval (module 531) — FOCUS point 2

- Module 531 (« DeepEval, test d'équivalence modèle↔code ») amené vers PROBATION EN SERVICE (4.5). FOCUS point 2
  (F-02, « Squelette au maximum » : tout appel de modèle qui revient devient du code) : remplacer un appel de modèle par
  du code n'est sûr que si l'on PROUVE que le code rend la même sortie. DeepEval est cette barrière — sans elle, un
  « squelette » peut dériver en silence du comportement qu'il remplace.
- Un job ajouté au workflow Barrières : « 6. DeepEval (équivalence) » installe deepeval==4.3.7 et porte son TÉMOIN en CI
  (comme Semgrep et lychee) : une métrique d'équivalence SANS modèle (ExactMatch) DOIT accepter une réécriture
  équivalente et DOIT refuser une réécriture fautive. « valide » n'avance plus sans ce job vert.
- Sonde barrieres-deepeval (rôle gatus_preuves) : la dernière passe finie du workflow Barrières sur main est verte
  (conclusion success → son job DeepEval y est passé), lue par Gatus via l'API GitHub publique. Objectif Sloth
  slo/deepeval.yaml (deepeval-travail), déclaré dans verite_slo. Sonde absente = aucune série = objectif illisible
  (règle 3 de la charte), jamais vert par défaut. Preuve de travail de la fiche 531 (docs/SLO_MODULES.json) = cet objectif.
- Canari canari-deepeval (job Nomad batch périodique, toutes les 6 h, VPS) : installe deepeval dans un conteneur jetable,
  ExactMatch accepte la réécriture équivalente et refuse la fautive ; battement Gatus deepeval-temoin (preuve de bout en
  bout 5c). La fiche du module exige « chaque semaine » ; toutes les 6 h dépasse ce plancher. Jeton Gatus posé par
  taches/canari_deepeval_jeton.yml.
- Une passe qui change .github/workflows ne peut être ni fusionnée ni promue par le jeton d'Actions : fusion et promotion
  de « valide » à la main par l'intégrateur, après barrières vertes. La protection de branche de main (job « 6. DeepEval
  (équivalence) » exigé) est posée à part par l'API GitHub.
