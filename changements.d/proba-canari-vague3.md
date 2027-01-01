## 01/01 : preuve CANARI (5c) lisible entre deux pushes — derniere vague du correctif #1096 sur le champ canari (FOCUS point 6, modules 154/173/180/181/271/278/395 vers EN SERVICE)

- Pourquoi (meme racine que #1096/#1100/#722) : Gatus recharge conf.d tout seul et remet ses compteurs a zero a chaque
  rechargement ; la serie d'un canari POUSSE (external-endpoint, type UNKNOWN, heartbeat) DISPARAIT alors (absente, pas 0)
  jusqu'au prochain push (le job canari passe toutes les 6 h). #1096 a rendu lisible la preuve 5c de 8 modules et #1100 le
  SLI travail (5t) de 11 autres. Restait, signale par #1100 lui-meme, la preuve 5c de ces modules : leur champ
  `preuve.canari` lisait encore la serie poussee en INSTANTANE (`source`) et en `max_over_time[1h]` (`promql`) -> 5c
  illisible entre deux pushes -> `empire:preuve:ok{niveau="5"}` absent -> le portillon `empire:preuve:stable` (>= 90 % de
  densite sur la fenetre de remontee de 1 h) n'accumule jamais son heure -> le module reste en PROBATION (4,5) sans jamais
  monter a EN SERVICE (5).
- Correctif (docs/SLO_MODULES.json seulement, champ preuve.canari) : la `source` ET la valeur `promql` de la preuve canari
  enveloppent la serie dans `last_over_time(gatus_results_endpoint_success{name="<canari>"}[<fenetre>])` au lieu de la
  lecture instantanee / `max_over_time`. `last_over_time` reflete le DERNIER resultat du canari : un echec FRAIS apparait
  tout de suite (« jamais faux » preserve), il n'est PAS masque par une reussite ancienne dans la fenetre comme le ferait
  `max_over_time`. Meme forme exacte que graphiti #364, deja corrige par #1096.
- Garde-fou : on enveloppe SEULEMENT des series POUSSEES (external-endpoints, heartbeat + token, dans
  roles/gatus_preuves/templates/56-modules.yaml.j2) -- verifie pour les 7 canaris. Les sondes SONDEES EN CONTINU (type
  HTTP/TCP, toujours presentes) ne sont jamais enveloppees, car les envelopper MASQUERAIT une vraie panne continue.
- Fenetres = fraicheur declaree de la fiche = intervalle heartbeat du external-endpoint (>= cadence reelle du canari, job
  Nomad toutes les 6 h) :
  - 7h : #271 prefect-reprise (canari-reprise-prefect, heartbeat 7h).
  - 26h : #154 scorecard (canari-scorecard), #173 montage-mpt (canari-montage-mpt), #180 librosa (canari-librosa),
    #181 auto-subtitle (sous-titres-canari), #278 scrapling (canari-scrapling), #395 yt-dlp (canari-yt-dlp) -- tous
    heartbeat 26h, fiche « 26 h sans battement = rouge ».
- NON touche (garde-fou) : #364 graphiti (deja fait par #1096) ; #269 litestream, #338 changedetection, #336 horizon --
  leur `preuve.canari` est `sans_objet` (« module cadence : la charte ne demande pas de canari »), aucun motif poussee
  instantane / max[1h] a envelopper.
- NON touche aussi : le seuil 90 % du gate stable/remontee (decision charte d'Ocyan), le template moteur
  roles/verite/templates/regles_niveaux.yml.j2, et les champs sli_requete des fiches (regle 9 preuve_travail intacte).
- Refs #722 (bug connu : Gatus remet ses compteurs a zero a chaque rechargement).
