### ansible-pull : une fiche changée ne rejoue plus prefect_worker, et le minuteur de la tour part à l'heure (FOCUS point 6, #686)

- Passage de #1006 (31/12, 498 s, code 0) : 92 s de prefect_worker, que le commit ne touchait pas. Quatre commentaires du
  rôle citaient le chemin complet des fiches, et roles_a_jouer.py y voyait une lecture. Les commentaires disent maintenant
  « SLO_MODULES.json » ; le rôle ne lit jamais ce fichier.
- Minuteur de la tour : AccuracySec passe de 1 min à 1 s. Il ajoutait jusqu'à 1 min à la minute d'attente entre deux
  passages (creux de 70, 72 et 77 s mesurés).
- Preuve : tests/test_fiche_sans_prefect_worker.py, rouge sur main, vert ici.
