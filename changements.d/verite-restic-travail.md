## 24/12 : #268 restic — objectif de travail branché sur le heartbeat réel, flip 4.0 → 4.5 (FOCUS point 6)

restic (« fichiers sans perte », #268) répondait (niveau 4) mais son TRAVAIL n'était pas prouvé : la fiche avait
`preuve.travail = {a_poser: ...}`, donc la porte de complétude de `regles_niveaux.yml.j2` n'émettait aucune règle
4.5t → le module restait bloqué à 4.0, alors que sa sonde métier `sauvegarde-restic` est verte en direct.

Cette sonde est un vrai signal métier (pas un /health) : elle n'est verte que si `restic backup` et
`restic forget --prune` finissent à 0 (et `check --read-data-subset=5%` le dimanche) ET si `restic snapshots`
montre un instantané de la tour daté de moins de 26 h — une copie chiffrée, relue et datée chaque jour.

Trois pièces, aucune pièce maison, aucun champ `requis` truqué (tous déjà pleins) :
1. `slo/restic.yaml` — objectif Sloth natif `restic-travail` (99 %) sur la part du temps où `sauvegarde-restic` est verte ;
2. `docs/SLO_MODULES.json` #268 — `preuve.travail` passe de `a_poser` à `{"sloth": [["restic", "restic-travail"]]}` ;
3. `roles/verite/defaults/main.yml` — `restic` ajouté à `verite_slo` (sinon `slo/restic.yaml` est élagué avant compilation).

Module cadencé à canari `sans_objet` : la charte n'exige pas de canari, donc 4.5 = 4.5t seul (template L95/L103).
Preuve mesurée en direct après la passe verite chirurgicale (sloth generate + reload) : `empire:preuve:ok{numero="268",
niveau="4.5t"}` = 1, `empire:module:niveau{numero="268"}` = 4.5. Le niveau 5 suivra avec le budget d'erreur sur 30 j.
Réversible : retirer les 3 pièces → `slo/restic.yaml` élagué → 4.5t absent → retour à 4, aucun impact sur le service
(restic tourne déjà ; on n'ajoute qu'une règle de lecture).
