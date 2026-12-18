# Intégration : heartbeat-ame ne réveille plus Hermes pour une carte déjà en retard

- Mesuré le 18/12 : à 12 h 30 et 13 h 00 (ET), rien de nouveau, mais le filtre gate_heartbeat.sh réveillait l'agent
  à chaque passage parce que la carte t_ac5a8ea5 du plan-jour restait en retard. Le VPS montait à 34 % et 40 % à :02,
  ce qui casse la preuve d'1 h de l'eau (VPS sous 25 %).
- Le filtre garde maintenant le nombre de cartes en retard du passage d'avant et ne réveille que s'il augmente, comme
  pour les unités en échec. La règle des 3 h ramène toujours une carte qui reste en retard.
- Essai rouge d'abord (meme_carte_toujours_en_retard), puis vert.
