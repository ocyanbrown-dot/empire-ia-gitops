### Intégration : cAdvisor en job Nomad system (oui d'Ocyan 19/12 06:14Z) et swap de la tour relu toutes les 5 min (Refs #21)

- Ocyan 19/12 06:14Z : « Je dis oui pour C Advisor ». nomad/jobs/cadvisor.nomad.hcl : google/cadvisor v0.61.1, un par
  client Linux (vps, tour, portable_linux). Tour et VPS : image officielle ghcr.io/google/cadvisor figée par empreinte,
  options du README (privileged, montages en lecture seule, /dev/kmsg), cgroupns host, réseau de la machine, écoute sur
  le maillage seulement. portable_linux (sans Docker) : binaire de la release, somme SHA-256 vérifiée par Nomad. Le
  portable Windows n'en a pas (cAdvisor ne lit que Linux ; windows_exporter le mesure).
- --docker_only=false : CPU, mémoire et swap de chaque unité systemd (Hermes, LiteLLM, pièces maison). Relevé toutes les
  30 s, mesures lourdes coupées avec leur raison (disk, percpu en plus de la liste par défaut de cAdvisor).
- roles/nomad : plugin docker avec allow_privileged et volumes (pris au prochain redémarrage de Nomad, passage root).
- roles/verite : étiquette machine reprise des services Nomad ; règles service_systemd:swap:octets,
  service_systemd:cpu:coeurs et leurs 5 plus gros par machine ; objectif slo/cadvisor.yaml (sonde slo-cadvisor).
- Fiche 582 (docs/SLO_MODULES.json) et ligne 582 du registre ; pannes connues docs/erreurs_connues/cadvisor.md,
  nomad.md (C1 à C5), verite.md (V1, V2).
- Swap de la tour (99,9 % le 19/12 06:13Z, etat/swap_tour.txt figé depuis le 18/12 11:50 ET) : la minuterie eau-cause
  de la tour lit son swap comme le VPS (swap_cause.py en lecture seule, toutes les 5 min) et le pousse dans etat/ du VPS
  par la clé du contrôleur ; recopié aussi à chaque passage. Le rapport de root du rôle atop reste sur le disque.
