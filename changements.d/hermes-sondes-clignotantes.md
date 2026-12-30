## 30/12 02:55Z : verite, les sondes qui clignotent à cause connue ne réveillent plus Hermes à chaque fois (FOCUS point 2)

Mesuré dans Prometheus à 02:52Z : 122 envois d'Alertmanager vers Hermes en 24 h ; `netdata-parent-ml` a changé d'état 124
fois, `slo-eau` 63, `eau-vps-sous-25` 54, `slo-ansible-pull` 27. Chaque retour au rouge comptait comme une alerte nouvelle.
`hermes-gateway`, traitement des alertes compris, est le premier consommateur de CPU du VPS (environ 19 % de la machine sur
10 min), donc ces réveils nourrissent la sonde `slo-eau` elle-même.

Une sous-route donne à ces sondes et à `slo-eau-alertes` un groupe à part avec `group_interval: 6h` : un réveil par 6 h
environ, au lieu d'un par 15 min au pire. Récepteur et répétition inchangés. Causes suivies : #893 (Netdata), #254 (CPU du
VPS), #587 (passages trop longs). Une panne plus grave passe toujours par `SloBudgetEau*` et `Gitops*`, route générale.
Limite : un arrêt complet de Netdata sur la tour peut attendre jusqu'à 6 h avant d'arriver à Hermes. À retirer une fois
réparées. Test : tests/test_sondes_connues_groupe.py. Refs #724.
