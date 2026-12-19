### node-exporter en image Docker officielle, tenu à sa part de CPU (FOCUS point 3, #239)

- Job node-exporter en deux groupes, comme cAdvisor : image officielle prom/node-exporter (empreinte figée) avec
  cpu_hard_limit sur les clients qui ont Docker (tour, VPS), options du README (--net=host, --pid=host, / sur /host en
  rslave, --path.rootfs=/host) ; binaire officiel en raw_exec gardé pour portable_linux (sans Docker).
- Plugin docker des clients : allowed_modes pid ["", "host"] (sans lui, « cannot apply "pid_mode" configuration »).
- Essai Nomad 2.1.1 + Docker du 19/12 : 742 séries node_*, textfile lu, quota CFS posé ; mise à jour sur le port 9100
  sans conflit. Ancien chemin gardé : le rôle relance l'unité du paquet tant que 127.0.0.1:9100 ne répond pas.
