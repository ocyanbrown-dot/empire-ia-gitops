## 31/12 : le passage GitOps ne refait plus les relevés d'état que les battements écrivent déjà (FOCUS point 6)

FOCUS point 6 (alertes GitopsCommitTropLent, GitopsHorsSynchro6min et SloBudgetAnsiblePullPassage, module ansible-pull).

- **Cause mesurée** (passage de #1015, 322 s pour 300 s permises, code 0) : environ 100 s de relevés en lecture seule.
  `garde_derive.yml` joué deux fois (46 s au début, environ 27 s dans le rôle verite, dont une lecture des règles de
  Prometheus de 15,2 s pour un délai maximal de 15 s), et « Serveur Nomad lu » 27 s.
- **Déjà faits ailleurs** : `empire-battements-tour.timer` joue le même play de début (« always ») toutes les 20 min.
- **Correctif** : ces relevés sont sautés dans le passage rapide lancé par la tour, gardés dans les battements et quand
  le VPS est contrôleur. etat/garde_derive.txt et etat/nomad_lecture.txt ont donc jusqu'à 20 min environ.
- **Test** : `tests/test_releves_hors_passage.py`, 5 échecs sur main, 10 passés sur la branche.

Refs #686
