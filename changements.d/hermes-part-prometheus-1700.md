## 01/01 2:20 PM ET : part CPU de Prometheus de 1 300 à 1 700 MHz (FOCUS point 3)

Refs #836. `TacheNomadAuBoutDeSaPart` est revenue pour `verite-prometheus` à 19:08Z. La part de 1 300 avait été réglée sur
3 h 30 de mesures, sans compter deux charges :

- **Relecture de la configuration** : chaque fusion qui change les règles coûte environ 240 MHz de plus sur 15 min. Deux
  relectures en 10 min (18:46Z et 18:56Z) ont porté la moyenne à 1 675 MHz.
- **Commandes de session** : Nomad en garde 1 024 en mémoire, contre 244 deux heures avant. Le repos de Prometheus est
  passé d'environ 1 070 à 1 210 MHz, au-dessus du seuil de 1 170.

Le seuil passe à 1 530 MHz. La tour garde environ 738 MHz libres sur 1 138. Prometheus redémarre à la pose.
