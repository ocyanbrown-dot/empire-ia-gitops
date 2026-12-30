### Intégration : barrière Semgrep + pre-commit (module 53) — FOCUS point 1

- Module 53 (« Semgrep, pre-commit, GitHub Actions avec branche protégée ») amené vers PROBATION EN SERVICE (4.5).
  Objectif d'Ocyan (16/12 21:45Z « on ne veut pas d'erreurs du tout ») : aucune PR fusionnée sans Semgrep et pre-commit
  verts.
- Deux jobs ajoutés au workflow Barrières : « 4. Semgrep (analyse statique) » (ruleset local ci/semgrep, joué sur les
  fichiers .py/.sh touchés, hors ci/echantillons/) et « 5. pre-commit (hooks standards) » (.pre-commit-config.yaml, joué
  sur les fichiers touchés). Chacun porte son TÉMOIN en CI : un échantillon fautif DOIT être refusé, un bon DOIT passer
  (comme lychee et ansible-lint). « valide » n'avance plus sans ces deux jobs verts.
- Sonde barrieres-semgrep (rôle gatus_preuves) : la dernière passe finie du workflow Barrières sur main est verte
  (conclusion success → ses jobs Semgrep et pre-commit y sont passés), lue par Gatus via l'API GitHub publique. Objectif
  Sloth slo/semgrep.yaml (semgrep-travail).
- Canari canari-semgrep (job Nomad, toutes les 6 h, VPS) : Semgrep refuse l'échantillon fautif (shell=True) et accepte le
  bon ; battement Gatus semgrep-temoin (preuve de bout en bout 5c). Jeton Gatus posé par taches/canari_semgrep_jeton.yml.
- Une passe qui change .github/workflows ne peut être ni fusionnée ni promue par le jeton d'Actions : fusion et promotion
  de « valide » à la main par l'intégrateur, après barrières vertes. La protection de branche de main (jobs Semgrep et
  pre-commit exigés) est posée à part par l'API GitHub.
