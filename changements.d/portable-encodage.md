# Intégration : la réponse du portable ne casse plus le passage de la tour

Avant : Windows répondait en CP850, Ansible refusait le résultat et le passage de la tour finissait en code 2.

Après : la sortie passe par iconv -c, seul l'UTF-8 valide reste.
