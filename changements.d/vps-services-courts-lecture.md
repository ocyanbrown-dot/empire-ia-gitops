### Intégration : services courts et conteneurs du VPS lus ([F-24] étape 3)

- 7 à 8 % du VPS vont à des services courts sans nom. Le passage de la tour lit le journal de systemd (« Consumed … CPU
  time », 30 min, par unité) et docker stats, recopiés dans etat/vps_services_courts.txt.
