# Volume des images du registre local (job registre-images, image officielle distribution/distribution « registry ») :
# volume hôte dynamique de Nomad (plugin intégré « mkdir », Nomad 1.10 et plus), même modèle que backstage-postgres.
# Créé une fois par le play « Jobs Nomad » de site.yml (nomad volume create, seulement s'il n'existe pas encore), jamais
# supprimé par le dépôt : une image figée par empreinte dans un job (tag@sha256) doit rester lisible après un
# redémarrage. Le job registre-images le demande par son nom ; Nomad pose alors le registre sur la machine qui le porte.

name      = "registre-images"
type      = "host"
plugin_id = "mkdir"
node_pool = "default"

# Pas le VPS (plafond 30 %, [F-18]), pas le portable (pas de Docker, et il quitte le pool sur batterie).
# contrainte : images construites et servies sur un seul disque, celui de la tour (toujours allumée, Docker, Backstage)
constraint {
  attribute = "${meta.appareil}"
  value     = "tour"
}

capability {
  access_mode     = "single-node-writer"
  attachment_mode = "file-system"
}

# Le registre officiel tourne en root dans son conteneur (image registry, aucun USER) : dossier 0700 de root.
parameters {
  mode = "0700"
  uid  = 0
  gid  = 0
}
