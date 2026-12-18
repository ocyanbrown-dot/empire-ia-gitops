### Intégration : masque du connecteur par gitleaks, fichiers modifiés seulement (en ombre)

- Cause racine des pointes du VPS à :02 et :32 (18/12) : generer_masque.py (pièce maison, hors dépôt) relisait tout le
  contenu de ~/.hermes, ~/empire-ia et ~/duet toutes les 30 min (180,8 s de 14:30:43 à 14:33:44).
- Nouveau rôle masque_connecteur (VPS) : gitleaks (règles par défaut + motif de l'ancien masque) ne relit que les
  fichiers dont le ctime a bougé, passage complet une fois par jour, CPUQuota 25 %, Nice 19, à :15 et :45.
- En ombre : écrit masque_connecteur/masque.json et etat/masque_gitleaks.txt (comparaison avec l'ancien), sans toucher
  mcp-duet. La bascule et l'arrêt de l'ancien viennent après la preuve.
- Test : tests/test_masque_gitleaks.py (2e passage sans changement = 0 fichier lu).
- Colle ajoutée à ci/regles/pieces_depot.txt : masque_gitleaks.py. Raison : gitleaks n'a pas de mode « fichiers
  modifiés seulement » hors Git et n'écrit pas la liste de chemins que lit lancer_sandbox.sh de mcp-duet ; la colle ne
  fait que lister les fichiers modifiés et écrire masque.json, la recherche des secrets est faite par gitleaks. Elle
  remplace generer_masque.py (qui cherchait lui-même avec grep). Aucun module officiel ne la remplace encore.
