### Nomad : un serveur par appareil, préparé (FOCUS point 3, #239)

- Ocyan 19/12 04:39Z : « Oui, ajoute un serveur nomade par appareil. » Le modèle du client Nomad (Linux et Windows)
  liste tous les serveurs du groupe nomad_serveurs (nomad_serveurs_adresses) ; chaque serveur rejoint les autres par le
  maillage (server_join.retry_join), revient après un arrêt (rejoin_after_leave) et lit ses délais de Raft dans
  nomad_raft_multiplier (1, défaut de Nomad).
- Test nomad_serveurs_impair : jamais un nombre pair de serveurs (2 serveurs = aucune panne tolérée).
- Pannes connues S1 à S7 dans docs/erreurs_connues/nomad.md.
- Rien ne change sur les machines : l'inventaire garde la tour seule ; le VPS et le WSL2 du portable (#237) entrent
  ensemble dans un commit suivant.
