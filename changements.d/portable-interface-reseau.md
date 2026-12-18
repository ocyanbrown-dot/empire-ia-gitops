### Intégration : agent Nomad du portable, interface réseau du maillage

- 18/12 18:53 ET, lu sur le portable : config valide, mais l'agent sortait en code 1 (« fingerprinting failed: … No
  default interface found with matching IP »). client.network_interface (réglage officiel de Nomad) retient l'interface
  du maillage par son réseau 100.64.0.0/10 (modèle go-sockaddr), sans nom écrit en dur. La config changée relance
  l'agent (gestionnaire du rôle).
