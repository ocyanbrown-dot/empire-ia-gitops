### Intégration : lecture du portable hors Mitogen, avec délai

- 18/12 18:11 ET : le passage de la tour est resté figé sur la lecture de l'agent Nomad du portable (tâche déléguée au
  portable Windows dans le premier play, sous Mitogen, qui ne gère pas Windows).
- Le premier play passe en stratégie normale ; les tâches déléguées au portable et la lecture du serveur Nomad ont un
  délai (timeout). tests/test_portable_sans_mitogen.py garde toute la classe : tout play qui touche le portable est hors
  Mitogen, toute tâche déléguée au portable a un délai.
