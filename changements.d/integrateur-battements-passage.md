### Intégration : battements Gatus sur leur propre minuterie, passage complet espacé à 6 h (Refs #21)

- Avant : le passage complet d'ansible-pull revenait 30 min après la fin du précédent et durait jusqu'à 28 min ; il gardait le verrou, et un commit vert attendait sa fin (1700 à 2800 s de « valide » à appliqué). Il ne pouvait pas être espacé : il envoyait seul les battements Gatus derive-empire-ia (2 h), hermes-regles et charte-chargee (70 min).
- Après : empire-battements.timer (toutes les 20 min) joue sur le VPS les seules tâches étiquetées `battements` (rôles etat_runtime et derive, relecture de SOUL.md et sondes de hermes_config). Le passage complet revient 6 h après le précédent. Un commit vert est pris par la minuterie rapide sans attendre le verrou.
