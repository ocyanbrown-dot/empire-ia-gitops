### Nomad : latence du maillage et serveurs lus à chaque passage (FOCUS point 3, #239)

- etat/nomad_lecture.txt ajoute `nomad server members` et la latence tour vers VPS lue dans Prometheus (blackbox icmp :
  dernière, p50 et p99 sur 1 h). Nomad demande moins de 10 ms entre serveurs : mesure à lire avant d'activer le serveur
  du VPS (Ocyan 19/12 04:39Z, un serveur par appareil).
