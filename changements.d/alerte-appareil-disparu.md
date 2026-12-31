## 30/12 : alerte « appareil disparu » — un membre du cluster éteint/débranché page (FOCUS point 3)

Point 3 (l'eau, répartition de charge) : un appareil qui disparaît cesse silencieusement de porter sa part,
et la répartition devient fausse sans que personne ne le sache. Jusqu'ici rien ne prévenait.

- **Trou** : `MachineMuette` (`up{job="node"} == 0`) ne couvre que les cibles **statiques** (tour, VPS) et le
  seul cas « encore découverte mais muette ». Un **client Nomad éteint quitte la découverte** : sa série
  `up{job="nomad"}` disparaît purement, donc `up==0` ne se déclenche jamais. C'est exactement pourquoi le
  portable4 est resté éteint ~2 jours sans la moindre alerte.
- **Correctif** : nouvelle alerte `AppareilDisparu` dans `roles/verite/templates/regles_verite.yml.j2`. Elle
  compare l'ensemble des membres vus ces 2 derniers jours (`max_over_time(up{job="nomad"}[2d])`) à ceux
  présents maintenant ; tout membre connu mais absent depuis 10 min **page**, nommé (ex. `empire-ia-portable4`).
  `severity: page` → même routage ntfy que `MachineMuette`/`CanariEnEchec` (aucun changement d'alertmanager).
- **Se réarme seul** : dès que l'appareil revient, sa série `up` réapparaît et `unless` le retire — plus d'alerte.
  Vérifié en direct : 0 appareil disparu actuellement (portable4 de retour inclus).

Refs #970
