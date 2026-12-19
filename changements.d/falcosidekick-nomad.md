### falcosidekick en job Nomad system (FOCUS point 3, [F-27], #239, lot B)

- nomad/jobs/falcosidekick.nomad.hcl : falcosidekick 2.35.1 (release officielle, somme SHA-256 vérifiée par Nomad), un
  par machine où Falco tourne (meta.falco posée par le rôle falco, aucune machine nommée), même config que l'unité.
- Jeton Gatus et adresse de Gatus de chaque machine dans la variable Nomad nomad/jobs/falcosidekick ; chaque machine
  n'écrit que sa clé, avec ?cas=.
- Rôle falco : l'unité reste tant que le job ne sert pas sur la machine ; masquée seulement quand
  127.0.0.1:2801/healthz répond, sinon relancée au même passage.
- Pannes connues : docs/erreurs_connues/falco.md. Essai : Nomad 2.1.1 en mode dev, alerte reçue par un faux Gatus.
