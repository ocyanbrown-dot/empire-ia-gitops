### Portables Ubuntu : pilote Wi-Fi iwl4965 sans agrégation 802.11n (portable1) (#622)

- FOCUS point 3 (l'eau : portable1 reste un client Nomad joignable par le maillage, qui passe par son Wi-Fi).
- Console de portable1 inondée le 19/12 (2528 lignes en 30 min à 23:22Z) : « BUG_ON idx doesn't match seq control »,
  « Received BA when not expected ». Défaut connu du microcode de la 4965AGN dans l'agrégation 802.11n.
- alimentation_portable pose /etc/modprobe.d/iwl4965.conf (options iwl4965 11n_disable=1, réglage officiel du pilote)
  seulement là où /sys/module/iwl4965 existe, recharge le module (détaché, puis attente du retour de l'hôte) et relit
  11n_disable dans /sys. portable2 (iwl3945) et portable3 (iwlwifi) ne sont pas touchés.
- Preuve rouge puis vert : tests/test_portable_iwl4965.py (rouge sur main, vert sur la tête).
