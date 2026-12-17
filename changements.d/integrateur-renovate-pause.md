### Intégration : fusion automatique de Renovate suspendue pendant la mise en service d'ansible-pull (Refs #21)

- Avant : Renovate fusionnait seul ses PR dès que les barrières étaient vertes, et chaque fusion relançait un passage d'ansible-pull.
- Après : Renovate ouvre encore ses PR mais n'en fusionne plus aucune. Décision d'Ocyan du 17/12 22:44Z : un seul module jusqu'à EN SERVICE, ansible-pull, rien d'autre. La fusion automatique revient quand ansible-pull est EN SERVICE.
