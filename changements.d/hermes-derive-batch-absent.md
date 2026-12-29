### derive-nomad : un job batch fini puis nettoyé par Nomad n'est plus une dérive

- FOCUS point 6. `NomadSpecDerive` était en feu depuis 11:05Z le 29/12 pour `honcho-mcp-image` : ce batch ponctuel a fini,
  Nomad l'a nettoyé, et `nomad job plan` montrait alors le job entier comme ajouté. L'alerte ne pouvait pas s'éteindre et
  masquait une vraie dérive d'un autre job. Il est maintenant compté à part (`empire_nomad_derive_absent`). Un service, un
  job system ou un périodique absent reste une dérive. Test pytest rouge avant, vert après. Refs #872.
