## litestream : part CPU réglée sur sa mesure, canari-falco retrouve sa place sur le VPS (FOCUS point 3)

Refs #880.

- **Panne** : depuis le 30/12 03:41Z, la copie VPS de `canari-falco` attend une place (100 MHz demandés, 65 libres).
  `prohibit_overlap` bloque alors tous les passages suivants, tour comprise : plus aucune preuve de détection Falco.
- **Cause** : `litestream`, posé vers 03:25Z, réserve 55 MHz et fait passer la place libre du VPS de 120 à 65 MHz.
- **Mesure** (Prometheus de la tour, 03:41Z à 05:31Z, un relevé toutes les 5 min) : `litestream` prend 2 à 6 MHz.
- **Correctif** : tâche `replique`, 55 -> 15 MHz. La place libre attendue est de 105 MHz. Rien d'autre ne change.
- **Effet de bord** : `litestream` redémarre une fois à la pose.
- **Retour arrière** : remettre 55.
