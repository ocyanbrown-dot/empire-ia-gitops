## 02/01 : appels-repetes ne relit plus 7 jours de Langfuse à chaque passage (FOCUS point 3)

Alerte `SondeGatusRouge` sur `departs-en-retard`, 02/01 03:36Z (22:36 le 01/01 à Toronto). Le flux relisait 7 jours de
générations toutes les 30 min, environ 10 min par passage, parfois plus que sa limite de 900 s. Il tenait alors la seule
place du worker du VPS près de 30 min et six passages attendaient derrière lui.

- `roles/production_flux/files/appels_repetes.py` : les générations allégées sont gardées dans
  `etat/appels_repetes_generations.json` (lisible par son propriétaire seulement). Un passage relit les 6 dernières heures
  avant la dernière lecture, puis la suite. Le rapport couvre toujours 7 jours.
- La lecture se fait par tranches d'un jour, gardées une à une : un passage coupé reprend où il en était.
- Cache absent ou illisible : les 7 jours sont relus.
- Limite : une génération reçue par Langfuse plus de 6 h après son début n'est pas comptée.

Test : tests/test_appels_repetes_reprise.py (rouge avant, vert après). Refs #728.
