# Intégration : la tour rejoue vraiment les rôles touchés

Avant : ansible-pull clone sans historique. Le commit de référence n'était pas dans le clone, Git échouait, et chaque play était sauté. Les passages sortaient en code 0 sans rien poser.

Après : référence absente ou lien invisible pour Git = on part du dernier commit appliqué, que le clone a. Un doute restant se voit dans le bilan (changed).
