## 30/12 : Rééquilibreur — jauges Prometheus (rendre la répartition visible et alarmable) (FOCUS point 3)

Le Rééquilibreur (#973) tourne toutes les 15 min en batch : ses logs sont ramassés par le GC dès qu'il finit, donc
sa décision n'était visible nulle part. On expose son état en jauges, écrites dans le collecteur textfile de
node_exporter (même motif que `delais.py` : le dossier reste à root, seul le fichier est à `godadmin`, écriture SUR
PLACE car on ne peut pas créer de `.tmp` voisin dans un dossier root).

- `roles/verite/files/reequilibreur.py` — `ecrire_metriques` écrit désormais sur place le fichier pré-créé et ajoute
  deux jauges utiles (une « écart % » seule serait inutile ici : l'écart reste ~79 points de façon LÉGITIME, car la
  tour est le seul nœud toujours allumé et porte les services à état + leurs données) :
  - `empire_reequilibreur_spread_actif` (1 si l'algorithme vivant de Nomad est `spread`, 0 si binpack est revenu) —
    c'est l'alarme « binpack a glissé » qu'on voulait, en complément de l'auto-guérison `[R-18]` ;
  - `empire_reequilibreur_candidat_present` (1 si une allocation VRAIMENT déplaçable est bloquée sur un nœud chaud) —
    le seul vrai signal « de l'eau devrait couler et ne coule pas » ; 0 aujourd'hui (tout ce qui est sur la tour est
    épinglé pour ses données ou son adresse fixe, donc rien de déplaçable n'y traîne).
  - plus `empire_reequilibreur_ecart_pct`, `_actif`, `_deplacements`, `_passage_horodatage` déjà présents.
- `nomad/jobs/reequilibreur.nomad.hcl` — `REEQ_TEXTFILE` pointe le fichier du collecteur textfile.
- `roles/node_exporter/tasks/main.yml` — pré-crée `empire_reequilibreur.prom` (propriété `godadmin`, 0644) comme les
  autres fichiers de mesures.
- `tests/test_reequilibreur.py` — 3 tests de plus (27 au total) : les jauges sont écrites, `spread_actif=0` et
  `candidat_present=0` rendus, chemin vide sans effet.

Refs #972
