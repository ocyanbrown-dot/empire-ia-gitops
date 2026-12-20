- Relayeur (issue #670, FOCUS point 3) : job Nomad périodique `relayeur` sur la tour. La nuit (18 h à 7 h, Toronto), il
  relance `claude -p` en mode auto depuis la note de relais d'une session arrêtée (~/travail/relais). Arrêts : module
  terminé, aucun nouveau commit, erreur ou limite d'usage, 6 relais par nuit, 7 h, une seule instance. Avis ntfy par
  Alertmanager (route sans Hermes), sonde Gatus `relayeur`, test tests/test_relayeur_nomad.py.
