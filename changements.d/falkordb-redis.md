# Intégration : FalkorDB 6.2.1 en variante Redis (passage de la tour en code 0)

Avant : la PR Renovate 73 a monté FalkorDB de v4.24.1 à 6.2.1. Depuis 6.2, l'étiquette nue lance Valkey 9.2, qui ne relit pas le volume écrit par Redis ; le conteneur graphiti-falkordb ne devenait jamais sain et le passage rapide de 18:49 ET a fini en code 2 sur la tour.

Après : image 6.2.1-redis (Redis 8.10.2, même version de FalkorDB), qui relit le volume existant. Aucune donnée touchée. Refs #21.
