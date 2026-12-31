### Hermes : l'unité netdata ne repart plus quand l'API Nomad n'a pas répondu (FOCUS point 6, #239)

- roles/netdata/tasks/main.yml : lecture du job réessayée 5 fois ; l'unité ne reprend que si l'API a répondu 200 ou 404. Une
  lecture ratée ne dit rien du job : le 30/12 à 23:52Z, elle a relancé netdata.service sur le VPS à côté du conteneur.
- Test tests/test_netdata_api_illisible.py : rouge sur main, vert avec. Panne inscrite dans docs/erreurs_connues/netdata.md.
