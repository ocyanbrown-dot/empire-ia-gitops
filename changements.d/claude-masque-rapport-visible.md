### Intégration : le masque par gitleaks dit « en cours » et ses échecs dans son rapport

- 18/12 15:56 ET : la 1re passe de 15:45 n'avait rien écrit dans etat/masque_gitleaks.txt, et l'échec n'allait qu'au
  journal systemd, que le connecteur ne lit pas. Le rapport est écrit dès le début (« en cours »), puis remplacé par le
  résultat ou par « ÉCHEC » avec la cause (masque inchangé). Test : tests/test_masque_gitleaks.py.
