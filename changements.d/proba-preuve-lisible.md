## 01/01 : preuves canari lisibles entre deux pushes — Gatus remet ses compteurs a zero au rechargement (FOCUS point 6, modules 12/53/158/344/345/347/364/531 vers EN SERVICE)

- Pourquoi (mesure en direct) : Gatus recharge conf.d tout seul (rechargement frequent) et remet ses compteurs a zero a
  chaque rechargement (meme bug que slo/battements.yaml #722). La serie d'un canari POUSSE (`*-temoin`, type UNKNOWN,
  pousse toutes les 6 h) DISPARAIT alors (absente, pas 0) jusqu'au prochain push. Resultat : la lecture instantanee de la
  source `count(gatus_results_endpoint_success{name="<temoin>"})` devient absente -> la preuve `5c` est ILLISIBLE entre
  deux pushes -> `empire:preuve:ok{niveau="5"}` absent -> le portillon `empire:preuve:stable` (>= 90 % de densite sur la
  fenetre de remontee de 1 h) n'accumule jamais son heure -> le module reste en PROBATION (4,5) sans jamais monter a
  EN SERVICE (5). Graphiti #364 a ete observe a 4,5 depuis ~12 h apres etre monte a 5 pendant ~13,5 h dans une fenetre
  calme sans rechargement Gatus — preuve directe que seule la lisibilite de la serie manque, pas le travail.
- Correctif (par fiche, docs/SLO_MODULES.json seulement) : la source ET la valeur de la preuve canari lisent
  `last_over_time(...[<fenetre de fraicheur>])` au lieu d'une lecture instantanee / `max_over_time`. `last_over_time`
  reflete le DERNIER resultat du canari : un echec FRAIS apparait tout de suite (« jamais faux » preserve), il n'est pas
  masque par une reussite ancienne dans la fenetre comme le ferait `max_over_time`. Prior art : outils/derive_reference.py
  (#1071/#992, fenetre 7 h « le canari passe toutes les 6 h »).
- NON touche : le seuil 90 % du gate `stable`/`remontee` (decision charte d'Ocyan), ni le template moteur
  roles/verite/templates/regles_niveaux.yml.j2, ni les champs `sli_requete` des fiches (regle 9 preuve_travail intacte).
- Fenetres = >= cadence reelle du canari (cron du job Nomad canari-*, verifie en direct) :
  - 7h : #158 conftest (41 1/6), #344 molecule (47 2/6), #347 lychee (47 2/6), #53 semgrep (23 */6),
    #531 deepeval (41 */6), #364 graphiti-preuve (17 3/6).
  - 2d : #12 et #345 ansible-lint (le canari-ansible-lint tourne en 6 h mais la fiche declare une fraicheur de 26 h ;
    2d couvre les deux).
- Refs #722 (bug connu : Gatus remet ses compteurs a zero a chaque rechargement).
