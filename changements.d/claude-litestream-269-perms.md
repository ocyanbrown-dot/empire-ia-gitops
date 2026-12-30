## Litestream #269 : gabarit de config lisible par la tâche — FOCUS point 6

Au déploiement, la tâche `replique` de `litestream` échouait en boucle :
`open .../local/litestream.yml: permission denied`. Cause : l'agent Nomad tourne en
**root** et rend les gabarits en `root:root` ; avec `perms = "0600"` la tâche, qui
tourne en `user = "godadmin"`, ne pouvait pas ouvrir son propre fichier de config
(`litestream -config …`). Les scripts des autres jobs raw_exec passent déjà parce
qu'ils sont en `0755` (lisibles par tous).

Perms des deux gabarits `local/litestream.yml` (job `litestream` tâche `replique`, et
job `canari-litestream` tâche `verifie`) : `0600` → `0644`. Le fichier ne contient
aucun secret en clair — uniquement des chemins (dont celui de la clé SFTP, pas la clé)
et la clé d'hôte SSH **publique** de la tour. Les secrets réels restent ailleurs
(`secrets/gatus.env` en `env = true`, jamais ouvert par la tâche ; la clé privée en
`~/.ssh/id_ed25519_tour` 0600 godadmin).

Témoin déjà obtenu côté sûreté : agentgateway (PID 952, passerelle GLM) intact pendant
toute l'attache, `data.db` non modifiée, dossiers meta hors des dossiers Hermes/GLM.
