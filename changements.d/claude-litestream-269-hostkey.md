## Litestream #269 : clé d'hôte SFTP = ECDSA (poignée golang) — FOCUS point 6

Après le correctif de perms (#929), la tâche `replique` échouait sur la poignée SFTP :
`ssh: handshake failed: ssh: host key mismatch`. La tour (10.77.0.5) présente trois clés
d'hôte (ed25519, rsa, ecdsa, toutes confirmées par `ssh-keyscan`) ; le client SSH golang
de litestream 0.5.21 négocie vers **ecdsa-sha2-nistp256**, pas ed25519.

Preuve empirique sur le VPS (base jetable, `litestream replicate` réel) : avec la clé
**ed25519** → `host key mismatch` à tous les coups ; avec la clé **ecdsa** → poignée OK,
réplication démarrée (`replicating to type=sftp host=10.77.0.5:22`). litestream n'expose
pas `HostKeyAlgorithms` en config, donc on fixe directement la clé du type qu'il négocie.

`host-key` des deux gabarits `local/litestream.yml` (job `litestream`/`replique` et
`canari-litestream`/`verifie`, deux bases chacun) : clé ed25519 → clé **ecdsa** de la tour.
Toujours une clé d'hôte **publique**, vérifiée et épinglée (pas d'`InsecureSkipVerify`).
