# Volume de données de PostgreSQL de Honcho (module 3) : volume hôte dynamique de Nomad (plugin intégré « mkdir »,
# Nomad 1.10 et plus, doc « Dynamic host volumes »). Même recette que backstage-postgres. Créé une fois par le play
# « Jobs Nomad » de site.yml (nomad volume create, seulement s'il n'existe pas encore) ; le job honcho le demande par
# son nom et Nomad pose alors le groupe sur la machine qui le porte. Les données ne sont jamais effacées par le dépôt.
#
# DÉCLOUAGE (24/12) : Honcho quitte la tour (classe calcul, saturée) pour portable_linux (jumeau calcul, toujours
# allumé, mémoire libre ~18 Go, disque ~1 To le 24/12). Le volume est donc épinglé à portable_linux, PAS à la tour.
# Le volume docker honcho_pgdata de la tour reste intact (rollback) ; ici les données sont restaurées depuis le
# pg_dump custom (runbook, pg_restore) puis vérifiées à l'identité (même nombre de lignes qu'avant la bascule).

name      = "honcho-postgres"
type      = "host"
plugin_id = "mkdir"
node_pool = "default"

# contrainte : volume de données de PostgreSQL sur le disque de portable_linux (cible du déclouage, toujours allumé,
# gros disque). La tour est écartée : c'est elle qu'on décharge.
constraint {
  attribute = "${meta.appareil}"
  value     = "portable_linux"
}

capability {
  access_mode     = "single-node-writer"
  attachment_mode = "file-system"
}

# Propriétaire 999:999 = l'utilisateur postgres de l'image officielle pgvector/pgvector:pg15 (Debian) ; 0700 comme
# l'exige PostgreSQL pour son dossier de données (docker-library/postgres #1420 : dossier remis à root). PGDATA pointe
# sur le sous-dossier pgdata du volume (voir le job).
parameters {
  mode = "0700"
  uid  = 999
  gid  = 999
}
