# Intégration : bilan de la tour recopié sur le VPS à chaque passage

La tour pousse son bilan, ses délais et son CPU dans etat/ du VPS à la fin de chaque passage (scp, clé du contrôleur déjà en place), au lieu d'attendre que le rôle ansible_pull_tour soit touché.
