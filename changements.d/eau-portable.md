# Intégration : le portable Windows appliqué par la tour (eau, FOCUS [F-12] point 3)

- La tour contrôleur applique aussi le portable (--limit vps,tour,portable), rôles touchés seulement ; portable
  éteint ou injoignable = ignoré, le passage finit en code 0.
- Clé SSH propre à la tour, autorisée sur le portable depuis le VPS (la clé du VPS ne le quitte jamais), from= l'adresse
  de la tour ; clés d'hôte du portable copiées depuis le VPS.
- Le play du portable n'est plus sous l'étiquette root (rien ne demande root sur le VPS ou la tour).
