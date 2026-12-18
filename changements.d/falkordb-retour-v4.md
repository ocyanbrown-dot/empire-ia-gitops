## Intégration : FalkorDB revient à v4.24.1, qui relit son propre volume

La cause relevée le 18/12 à 02:29Z : FalkorDB 6.2.1 s'arrête au chargement parce que le volume contient des écritures
au format d'effets 2 (écrites par v4.24.1), qu'il ne lit pas. v4.24.1 relit ce volume ; aucune donnée retirée. La montée
en 6.x passera par une migration du volume.
