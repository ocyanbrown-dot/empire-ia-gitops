# Intégration : les modules retirés ne redémarrent plus (eau, FOCUS [F-12] point 3)

- litellm-glm.service, retirée le 17/12, tournait encore 11 fois en 30 min sur le VPS (13,9 % de sa capacité). Une
  surcharge systemd (ConditionPathExists jamais vraie) l'empêche de démarrer, quel que soit l'appelant ; son fichier
  reste en place, rien n'est supprimé.
