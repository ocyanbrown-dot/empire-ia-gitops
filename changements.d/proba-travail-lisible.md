## 01/01 : preuves TRAVAIL lisibles entre deux pushes (last_over_time sur le SLI travail) — complement de #1096 (FOCUS point 6, modules 154/173/180/181/269/271/278/336/338/364/395 vers EN SERVICE)

- Pourquoi (mesure en direct, Prometheus tour 100.64.0.2:9095) : meme racine que #1096/#722. Gatus recharge conf.d tout
  seul et remet ses compteurs a zero a chaque rechargement ; une serie de canari POUSSE (type UNKNOWN, poussee ~6 h :
  graphiti-preuve, canari-*, changedetection-releve, sous-titres-canari) DISPARAIT alors (absente, pas 0) jusqu'au
  prochain push. #1096 a corrige la preuve 5c (docs/SLO_MODULES.json). Mais le SLI « travail » de ces fiches
  (slo/<svc>.yaml, error_ratio_query) lisait la MEME serie poussee de facon INSTANTANEE : sur une fenetre Sloth courte
  (5 min) entierement dans un creux, avg_over_time est absent -> slo:sli_error absent -> empire:preuve:ok{niveau="5t"}
  absent -> le portillon empire:preuve:stable (>= 90 % de densite sur 1 h) n'accumule jamais son heure -> 4,5t sans
  jamais monter a EN SERVICE. Mesure 12 h (empire:preuve:ok{niveau="5t"}, max 1438) : #364 graphiti 345, #271 674,
  #395/#180 702, #173/#338/#278 774, #154/#181/#269 798, #336 987 ; vs 1438 pour les modules a sonde CONTINUE.
- Correctif (slo/<svc>.yaml seulement) : error_ratio_query enveloppe la lecture poussee dans
  last_over_time(gatus_results_endpoint_success{...}[<fraicheur>]), comme slo/restic.yaml et slo/reconciliateur.yaml
  (#706). last_over_time reflete le DERNIER resultat : un echec FRAIS casse encore le SLO (« jamais faux » preserve),
  jamais masque par une reussite ancienne (JAMAIS max_over_time). Lisibilite corrigee (absent vs faux), garantie inchangee.
- Fenetres = fraicheur declaree de la fiche (>= cadence reelle du canari, cron du job Nomad canari-*, verifie en direct) :
  - 7h : #364 graphiti-preuve (meme fenetre que sa preuve 5c #1096), #269 litestream, #338 changedetection,
    #271 prefect-reprise.
  - 26h (fiche « 26 h sans battement = rouge ») : #395 yt-dlp, #180 librosa, #173 montage-mpt, #278 scrapling,
    #181 auto-subtitle, #154 scorecard.
  - 5h (flux 4 h, fiche 5 h) : #336 horizon.
- NON touche (garde-fou) : les sondes SONDEES EN CONTINU (type HTTP/TCP, toujours presentes) ne sont PAS enveloppees, car
  les envelopper MASQUERAIT une vraie panne continue — laissees telles quelles : *-barriere / barrieres-* (#53 semgrep,
  #531 deepeval, #344 molecule, #347 lychee, #12/#345 ansible-lint), et les selecteurs MIXTES dont une serie continue
  maintient le SLI lisible (#158 conftest conftest-temoin|canari-conftest, #22 uv, #337 rsshub, #286 redisvl,
  #51 routeur-semantique, glm/garde) — verifie en direct : leur empire:preuve:ok{niveau="5t"} est deja a 1438/1438.
- NON touche aussi : le seuil 90 % du gate stable/remontee (decision charte d'Ocyan), le template moteur
  roles/verite/templates/regles_niveaux.yml.j2, et les champs sli_requete des fiches (regle 9 preuve_travail intacte).
- Reste a faire (hors perimetre de cette PR, domaine de #1096 docs/SLO_MODULES.json) : la preuve 5c de 10 de ces modules
  (tous sauf #364) lit encore max_over_time[1h] / lecture instantanee et lapse pareil ; un correctif frere de #1096 sur
  leur champ canari est necessaire pour l'EN SERVICE complet.
- Refs #722 (bug connu : Gatus remet ses compteurs a zero a chaque rechargement).
