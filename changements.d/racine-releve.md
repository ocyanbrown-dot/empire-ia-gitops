### Intégration : relevé du passage root de la tour par un job Nomad (racine-releve)

- 19/12 10:49Z : le passage root de la tour échoue toujours à son essai à blanc (Gatus gitops_racine-tour « essai »)
  après la PR 528 ; son résumé est dans /var/log/empire-gitops-racine (0750, root), illisible par godadmin, et toute
  réparation du script root attend un passage root réussi.
- Nouveau job nomad/jobs/racine-releve.nomad.hcl : batch toutes les 15 min sur la tour (raison : le journal est sur son
  disque), raw_exec sous l'utilisateur de l'agent (root), lecture seule. Il n'écrit que des extraits dans
  alloc/data/racine.txt : dernier.txt, au plus 5 échecs de essai.log et de application.log avec leur TASK (300
  caractères), les bilans. Jamais --diff ni journal entier.
- Premier play de site.yml : lu par l'API officielle de Nomad (comme Trivy) et recopié dans etat/racine_releve_tour.txt
  sur le VPS, sans pouvoir faire échouer le passage.
- Erreurs connues : gitops_racine.md ligne 7 ; nomad.md ligne 22 nomme le job.
