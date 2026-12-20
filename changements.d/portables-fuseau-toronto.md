### Fuseau America/Toronto sur tous les appareils (#637)

- FOCUS point 3 (les machines de l'eau lisent la même heure qu'Ocyan).
- Ocyan 19/12 19:53 ET : « tous les appareils du système soit sur le même fuseau que moi. sinon ça porte à confusion. »
- Lu le 20/12 00:55Z : VPS, tour, Ubuntu de WSL2 et Windows de l'EliteBook déjà sur America/Toronto ; empire-ia-portable1,
  2 et 3 en Etc/UTC. Une seule source, fuseau_systeme (group_vars/all.yml), posée sur les portables Ubuntu par
  alimentation_portable (community.general.timezone, module officiel). Les jobs périodiques de Nomad gardent leur
  time_zone « America/Toronto » explicite ; aucun horaire ne bouge.
- Preuve rouge puis vert : tests/test_fuseau_systeme.py (rouge sur main, vert sur la tête).
