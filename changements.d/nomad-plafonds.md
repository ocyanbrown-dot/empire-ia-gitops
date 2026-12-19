### Intégration : Nomad tient lui-même les plafonds de CPU (FOCUS point 3, [F-25] point 6, [R-21], [F-26])

- Ocyan 19/12 03:26Z : « c'est pas GitHub [GitOps] qui devrait dire à Nomad de replacer son travail. Genre, Nomad, il
  devrait être autonome. Puis respecter les limites. [...] le VPS, c'est $30 max. Puis que la tour, puis le portable,
  c'est 85% max. » FOCUS point 3 (l'eau).
- Réservation des clients : chaque client Nomad réserve (bloc reserved, en MHz) la puissance qu'il mesure lui-même
  (cpu.totalcompute) x (100 - plafond) % : il n'alloue jamais plus que le plafond de sa machine, tous ses cœurs
  confondus. Les plafonds ne sont plus recopiés dans les rôles nomad et portable_windows : lus par lookup dans
  roles/eau/defaults/main.yml (eau_plafonds_pct, une seule source). Une machine absente de la liste prend le plafond
  des portables (classe portable) ou le plus strict. Le texte rendu des trois clients ne change pas (mêmes plafonds) :
  aucun redémarrage d'agent attendu.
- Un rôle qui lit le fichier d'un autre rôle par son chemin entier est rejoué quand ce fichier change
  (roles_a_jouer.py, script root lus_par).
- Jobs : chaque tâche Docker (Backstage et sa base, Graphiti, sa preuve, Sloth) a cpu_hard_limit = true. Parts
  resources.cpu inchangées : aucune mesure par tâche n'existait. Prometheus lit maintenant chaque agent Nomad (job
  nomad, /v1/metrics) : tache_nomad:cpu_mhz:pic_1j règle les parts, TacheNomadAuBoutDeSaPart dit quand une part est trop
  petite. raw_exec : pas de plafond dur possible (écrit, docs/erreurs_connues/nomad.md ligne 22).
- Autoscaler : APM officiel prometheus branché sur le Prometheus de la tour ; sonde HTTP retirée (#28813, santé par
  l'état des tâches). Aucune politique : aucun job n'a encore de copies à faire varier.
- Preuve : puissance totale, allouable et allouée de chaque nœud lue à chaque passage dans etat/nomad_lecture.txt ;
  test nomad_reserve (regles.py), tests/test_nomad_plafonds.py, outils/tests_prometheus/part_cpu_nomad.yml.
