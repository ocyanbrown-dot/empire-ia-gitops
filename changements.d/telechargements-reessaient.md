### Intégration : tout téléchargement externe réessaie

- 19/12 01:00Z : l'essai complet de main est tombé sur un délai TLS en téléchargeant gitleaks (Molecule, sans nouvel
  essai). Le téléchargement réessaie (5 fois, 15 s) ; un test garde la classe : tout get_url ou uri externe des rôles
  et des scénarios Molecule réessaie, sauf une lecture qui ne peut pas échouer.
