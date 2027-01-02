## Liaison de service Prefect any-to-any par le catalogue Nomad — FOCUS point 3 (une seule réalité)

Les workers Prefect rejoignaient le serveur par une adresse **codée en dur** : `127.0.0.1:4200`
pour les groupes `linux`/`vps` (un loopback qui n'est « local » que sur la tour et n'atteint le VPS
qu'au travers du tunnel autossh `prefect-vers-tour`), et `100.64.0.2:4200` figé pour le `conteneur`.
C'était un tour de passe-passe : si le serveur bouge de nœud, le worker ne le retrouve plus.

Désormais chaque groupe résout l'adresse par le **catalogue Nomad** :

```
PREFECT_API_URL=http://{{ range nomadService "prefect-server" }}{{ .Address }}:{{ .Port }}{{ end }}/api
```

Une seule réalité, lue là où Nomad la publie : **autoroute directe** vers le serveur où qu'il soit,
`change_mode = restart` pour que le worker suive le serveur tout seul s'il migre. Aucun appareil exclu —
tour, VPS, portables, et le worker Windows qui prenait déjà l'adresse du maillage par son profil.

Le tunnel autossh `prefect-vers-tour` (double-saut sur le VPS) devient inutile et sera retiré dans
l'incrément suivant, une fois les derniers consommateurs (sondes, rôles eau/verite) repointés sur le
maillage.

Refs : #1027
