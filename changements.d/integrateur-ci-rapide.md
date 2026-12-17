## 17/12 19:05Z : intégration, CI plus rapide sur les PR (lots de Molecule en parallèle), FOCUS point 6
- Ocyan 17/12 18:40Z « comment l'avancement pour être encore optimisé ? ». Avant : chaque commit attendait 4 min 30 à
  5 min 30 (Molecule 205 à 332 s sur les 15 dernières passes, lint 41 à 73 s), sur la PR puis encore sur main.
- Une PR ne rejoue plus que les lots de rôles qu'elle touche (molecule/default/lots.json : noyau, outils, prefect, glm,
  etat), chacun sur son runner, en même temps (matrice GitHub Actions). Une PR qui ne touche aucun rôle testé par
  Molecule ne la rejoue pas. Tout fichier commun (molecule/, requirements.yml, ansible.cfg, ce workflow) rejoue tout.
- Sévérité inchangée : un push sur main rejoue toujours tout en un seul passage, et « valide » n'avance que sur cet
  essai complet. ci/molecule_lots.sh refuse un rôle de converge.yml absent de lots.json (aucun essai oublié).
- Cache officiel actions/cache (et setup-python) pour les paquets pip ; les collections Galaxy l'étaient déjà. Aucune
  image Molecule à garder : le pilote tourne sur le runner lui-même (pas de conteneur).
- La note ci du commit porte maintenant la durée des barrières de la PR fusionnée (pr_N=…s) : etat/delais.txt montre
  l'avant/après sans autre outil.
