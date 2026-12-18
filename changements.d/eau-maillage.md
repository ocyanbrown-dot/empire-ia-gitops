# Intégration : le maillage est sondé par Gatus, ruche-sentinelle est arrêtée

Avant : ruche-sentinelle (script maison) tentait toutes les 10 min de surveiller la ruche et échouait (script du portable absent).

Après : Gatus sonde les API officielles de Headscale (/health) et de Nomad (chef de grappe sur le VPS et la tour, nœuds prêts au moins 2), toutes les 5 min ; ruche-sentinelle est arrêtée par le rôle modules_retires.
