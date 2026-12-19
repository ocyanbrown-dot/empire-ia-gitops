### Netdata : config posée à la main lue dans etat/netdata_config.txt avant son passage en job Nomad (FOCUS point 3, #239)

- Nouveau rôle netdata, joué sur le VPS et la tour : il lit /etc/netdata (lignes actives), la version et l'état de
  l'unité, retire les valeurs secrètes et les clés d'API (UUID de stream.conf), et écrit etat/netdata_config.txt (0640).
- Il ne change rien à Netdata. Étape suivante : recopier cette config dans le rôle, puis un job system en image Docker
  officielle avec cpu_hard_limit, comme node-exporter.
