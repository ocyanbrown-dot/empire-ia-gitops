## 31/12 : [D-45] — la limite données/sauvegardes porte sur l'intégrité, pas sur l'accès (FOCUS point 3)

Point 3 (l'eau et le cloud, répartition de charge, chaque machine sa juste part) : décharger une
machine pleine — déplacer un volume, migrer des données, recompresser pour libérer un disque — est
au cœur du point 3. Or la limite « données/sauvegardes » était formulée « jamais détruites », lue à
tort comme « ne pas toucher », ce qui **bloquait** toute optimisation d'espace légitime.

- **Décision d'Ocyan (31/12)** : « il faut changer la définition… c'est pas de toucher qui est
  important, c'est de les modifier [trafiquer]… tout peut être bougé pour optimisation d'espace, en
  autant que ça reste intact ». Les seuls verbes interdits sur données/sauvegardes : **supprimer**
  et **altérer / trafiquer**. Permis : déplacer, migrer, réorganiser, recompresser, optimiser
  l'espace — tant que les données restent **intactes et récupérables**.
- **Principe général** : une limite se formule « ne rien supprimer ni altérer », jamais « ne pas
  toucher / ne pas regarder » (le réflexe-frein que [D-43] abolit).
- **Inscrit** : nouveau point **[D-45]** dans `docs/DECISIONS.md`, raffinant [D-43]. Aucune autre
  règle, aucun test ni code touché — c'est une clarification de gouvernance, pour une seule réalité
  partagée par Hermès et chaque session.

Refs #1018
