### onWatch et squelette rejoignent le groupe des sondes à cause connue (FOCUS point 2, #724)

- onWatch arrêté faute de clé Z.ai (#481 : onwatch-quota-glm, preuve-onwatch-releve, slo-onwatch) et le compte des appels
  répétés (#215 : squelette) attendent une décision. slo-zram (#763), qui clignote, les renvoyait à Hermes comme nouvelles.
- Même sous-route que #768, quatre noms de plus ; récepteur et délais inchangés. À retirer une fois réparées.
  Test : tests/test_sondes_connues_groupe.py.
