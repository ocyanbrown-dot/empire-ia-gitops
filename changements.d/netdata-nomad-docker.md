### Netdata enfant en job Nomad, image Docker officielle tenue par cpu_hard_limit (FOCUS point 3, #239)

- Job netdata (system) sur chaque machine où Netdata pousse vers un parent (meta.netdata=enfant, posée par le rôle) :
  config recopiée de celle qui tournait (etat/netdata_config.txt, v2.13.1), clé d'API et parent par la variable Nomad.
- Le rôle netdata arrête et désactive l'unité seulement quand le tableau de bord local du conteneur répond, sinon il la
  relance. Essai Nomad 2.1.1 + Docker du 19/12 14:00Z : conteneur en marche, quota CFS posé, nom de la machine gardé.
