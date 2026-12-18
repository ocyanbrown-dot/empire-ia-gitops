### Intégration : l'eau dit à part ce que l'hyperviseur prend au VPS (18/12)

- roles/eau/files/eau_mesure.py : lit aussi le mode steal de node_exporter. etat/eau.txt ajoute sous chaque machine
  « dont X % pris par l'hyperviseur (steal), travail des services Y % ». Le verdict ne change pas : le CPU compté reste
  le total (la machine n'a pas eu ce temps), plafond VPS 25 %.
- roles/eau_top/files/eau_cause.py : le steal n'est plus présenté comme une part de « hors unités » (57 % pour 16.7 %
  le 18/12 05:35) ; il est dans le total, et le temps des services peut l'inclure.
