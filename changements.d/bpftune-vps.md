### Intégration : bpftune sur le VPS (oui d Ocyan 19/12 00:57 ET, issue #121)

- Ubuntu 24.04 n a pas le paquet. Le rôle installe le build officiel de oracle/bpftune (commit d5d9f60) rangé sur le
  VPS, seulement quand son empreinte sha256 est figée dans le dépôt : 1er passage = empreinte lue dans
  etat/bpftune_archive.txt, rien installé ; 2e commit = empreinte figée, installation et service actif.
