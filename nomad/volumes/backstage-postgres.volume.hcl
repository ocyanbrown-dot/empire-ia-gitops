# Volume de données de PostgreSQL de Backstage (392) : volume hôte dynamique de Nomad (plugin intégré « mkdir », Nomad
# 1.10 et plus, doc « Dynamic host volumes »). Créé une fois par le play « Jobs Nomad » de site.yml (nomad volume create,
# seulement s'il n'existe pas encore) ; le job backstage le demande par son nom et Nomad pose alors le groupe sur la
# machine qui le porte, sans nom de machine dans le job. Les données ne sont jamais effacées par le dépôt : ni
# « nomad volume delete », ni dossier supprimé (dossier host_volumes du data_dir de Nomad, /opt/nomad/data).

name      = "backstage-postgres"
type      = "host"
plugin_id = "mkdir"
node_pool = "default"

# Pas le VPS (plafond 30 %, [F-18]), pas le portable (il quitte le pool sur batterie, le catalogue doit répondre en
# tout temps).
# contrainte : volume de données de PostgreSQL sur un seul disque, celui de la tour (toujours allumée)
constraint {
  attribute = "${meta.appareil}"
  value     = "tour"
}

capability {
  access_mode     = "single-node-writer"
  attachment_mode = "file-system"
}

# Propriétaire 999:999 = l'utilisateur postgres de l'image officielle (Debian) ; 0700 comme l'exige PostgreSQL pour
# son dossier de données (docker-library/postgres #1420 : dossier remis à root, voir docs/erreurs_connues/backstage.md).
parameters {
  mode = "0700"
  uid  = 999
  gid  = 999
}
