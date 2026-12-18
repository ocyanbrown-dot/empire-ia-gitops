### Intégration : portable dans le groupe « default », pause sur batterie et reprise au secteur ([R-18])

- Le portable rejoint le groupe de machines « default » : un travail sans machine imposée peut y être placé.
- Réservation CPU du portable au plafond de 85 %, calculée depuis la puissance mesurée par Nomad.
- Débranché : tâche planifiée EmpireIA-Nomad-Batterie, `nomad node drain -enable` (plus de travail neuf, le travail
  en cours finit en 15 min). Rebranché ou démarré sur le secteur : EmpireIA-Nomad-Secteur, `nomad node drain -disable`.
  Filtré sur l'événement 105 de Kernel-Power (AcOnline). L'agent Nomad n'est plus tué sur batterie.
