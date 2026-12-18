# Intégration : un passage raté de la tour est rejoué

Avant : un passage en échec sur un commit n'était jamais refait (même commit = rien à faire), et le bilan partait par scp, qui n'arrivait pas.

Après : un repère d'échec fait rejouer le même commit toutes les 10 min jusqu'à un passage à 0 ; le bilan part par tar dans ssh.
