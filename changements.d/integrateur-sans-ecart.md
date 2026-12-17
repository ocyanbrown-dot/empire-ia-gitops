### Intégration : plus d'écart fixe de 8 min entre deux passages rapides (Refs #21, #17)

- Avant : un passage rapide commençait au plus tôt 8 min après la fin du précédent (cec630c). Un commit vert pouvait attendre 8 min plus la durée du passage.
- Après : le passage rapide part à la minute où la branche valide bouge. La charge d'Ansible baisse déjà par la cause (PR 64, 68, 69). Garde-fou décidé par la coordination : si etat/eau_top_vps.txt montre encore Ansible en tête ou le VPS au-dessus de 25 % sur 3 relevés, une limite basée sur la charge mesurée revient.
