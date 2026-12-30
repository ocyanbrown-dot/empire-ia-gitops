## Litestream #269 : ajustement des réservations CPU — FOCUS point 6

Les deux jobs posés par #927 (`nomad/jobs/litestream.nomad.hcl`,
`nomad/jobs/canari-litestream.nomad.hcl`) ne se plaçaient pas : le VPS, seul nœud
possible (les bases SQLite y vivent), est réservé à 2080/2200 MHz — 120 MHz libres.
Les réservations d'origine (replique 150, prepare 50 ; canari verifie 200, pousse 100)
dépassaient ce reste.

litestream en régime permanent n'utilise que quelques dizaines de MHz (réplication
SQLite incrémentale, sync ~1 s) ; la restauration du canari peut déborder au-dessus de
sa réservation (raw_exec ne plafonne pas le CPU). Réservations ramenées à des valeurs
honnêtes qui tiennent dans les 120 MHz quel que soit le modèle de comptage de Nomad
(somme des phases ou max des phases de cycle de vie) :

- `litestream` : prepare 50 → 15, replique 150 → 55 (somme 70, max 55).
- `canari-litestream` : verifie 200 → 25, pousse 100 → 12 (somme 37, max 25).

Mémoire inchangée (le VPS a ~1,5 GiB libre). Aucune logique modifiée ; seules les
réservations de planification bougent. La vraie saturation en réservation du VPS reste
un chantier distinct (dégonfler les fantômes), hors de ce lot.
