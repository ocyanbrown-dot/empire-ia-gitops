### Nomad partout : 3 serveurs (tour, VPS, Ubuntu du portable) (FOCUS point 3, #239)

- Ocyan 19/12 04:39Z « Oui, ajoute un serveur nomade par appareil », 16:01Z « c'est inacceptable » au report. Étape 2 :
  le VPS et portable_linux entrent dans nomad_serveurs dans le même commit (jamais 2 serveurs). Étape 1 (PR 554) déjà
  appliquée : raft_multiplier 5, règles Hyper-V nomad-rpc, nomad-serf et nomad-serf-udp relevées posées à 16:56Z.
  tests/test_nomad_trois_serveurs.py (test_trois_serveurs_dans_l_inventaire rouge sur main), fixture
  nomad_serveurs_impair et test_deux_serveurs_refuses suivent l'inventaire à 3.
