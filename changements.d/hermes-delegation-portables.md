### Copie restic sur portable : elle se préparait sur la tour (FOCUS point 6)

- 01/01 21:19Z : premier passage de #1076. Les tâches déléguées à portable1 ont tourné sur la tour, sans erreur : dépôt
  jamais créé, sonde sauvegarde-restic-portable rouge. La copie du VPS (268) n'est pas touchée.
- Cause : ansible-pull lance ansible-playbook avec « -c local », et les portables n'avaient pas ansible_connection.
- ansible_connection: ssh écrit pour les quatre portables Ubuntu et portable_linux ; portable.yml vérifie le nom de la
  machine avant d'écrire.
- Essai sur la tour (hostname, rien d'écrit) : sous « -c local », les quatre portables répondaient empire-ia-tour ; avec la
  ligne, chacun répond son nom.
- Preuve : tests/test_delegation_connexion_explicite.py, rouge sur main. Retour : retirer les deux lignes.
