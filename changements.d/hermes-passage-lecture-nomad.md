## 31/12 : une lecture de rapport trop lente ne fait plus échouer le passage GitOps (FOCUS point 6)

Issue #876. Le passage de #990 est sorti en code 2 à 09:15:42Z : « Serveur Nomad lu » a dépassé ses 60 s. Rien n'était
cassé dans le commit, repris en code 0 à 09:30:27Z.

- site.yml : les 5 lectures à délai du début du passage portent ignore_errors, parce qu'un « timeout: » d'Ansible échoue sans
  passer par failed_when.
- delais.py : un passage réussi du même commit remet empire_gitops_dernier_code_sortie à 0. Avant, GitopsPassageEnEchec
  restait en feu jusqu'au commit suivant.
- Test : tests/test_lecture_du_passage_jamais_fatale.py, 3 échecs sur main, vert ici.
