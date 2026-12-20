# Stockage raft d'OpenBao (job openbao, image officielle openbao/openbao) : volume hôte dynamique de Nomad (plugin
# intégré « mkdir »), même modèle que registre-images. Créé une fois par le play « Jobs Nomad » de site.yml (seulement
# s'il n'existe pas), jamais supprimé par le dépôt : les secrets rangés dans OpenBao doivent survivre à un redémarrage.

name      = "openbao-donnees"
type      = "host"
plugin_id = "mkdir"
node_pool = "default"

# contrainte : un seul disque pour le raft d'un nœud unique, celui de la tour (toujours allumée, Docker, adresse du
# maillage 100.64.0.2 que lisent les jobs et Prometheus)
constraint {
  attribute = "${meta.appareil}"
  value     = "tour"
}

capability {
  access_mode     = "single-node-writer"
  attachment_mode = "file-system"
}

# L'image officielle tourne sous l'utilisateur openbao (uid 100, gid 1000, lu dans l'image 2.7.4).
parameters {
  mode = "0700"
  uid  = 100
  gid  = 1000
}
