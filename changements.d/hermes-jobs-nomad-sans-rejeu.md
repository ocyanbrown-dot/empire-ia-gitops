### Un job Nomad changé ne rejoue plus les rôles qui ne le lisent pas (FOCUS point 2, #876)

- #943 ne changeait qu'un job : 5 rôles rejoués sans raison, 356 s de `valide` à appliqué pour 300 s permises.
- `roles_a_jouer.py` prenait pour une lecture du dossier un commentaire, le motif d'un autre job (`verite-*`) et le
  chemin des variables Nomad. Il compare maintenant le nom du job changé.
  Test : tests/test_job_nomad_sans_rejeu.py.
