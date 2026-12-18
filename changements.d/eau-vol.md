## Intégration : le VPS jugé sur le travail de nos services, part de l'hébergeur à côté (Refs #21)

- Ocyan 18/12 14:10Z « Oui aux deux » (question de 08:28 : juger le VPS sur le travail de nos services, part de
  l'hébergeur affichée à côté ; la part de l'hébergeur vient des crédits CPU de Hostinger, aucun module ne la contrôle).
- eau_mesure.py : verdict « VPS sous 25 % » et écart entre machines calculés sur le travail des services (CPU occupé
  moins steal) ; la raison affiche la part de l'hébergeur et le total à côté.
- slo/eau.yaml : bon = idle + iowait + steal (le steal ne compte plus contre nous), annotations alignées.

Preuve rouge-vert (F-16) : tests/test_eau_travail.py échoue sur main (VPS à 46 % dont 23,5 % de steal jugé NON) et
passe sur la tête (travail des services 22,5 %, OUI).
