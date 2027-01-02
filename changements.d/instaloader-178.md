## 01/01 : #178 Instaloader, sonde de travail — téléchargement Instagram pour la chasse aux virales (FOCUS point 6)

Instaloader (instaloader/instaloader, MIT ; module 178 du registre, issue #462) amené du niveau 1 (fiche « preuve à
poser ») vers PROBATION EN SERVICE avec une vraie logique métier PROUVÉE : un post Instagram public donne, sur le
disque, sa **vidéo** (.mp4 de plus de 100 ko) et sa **légende** — la matière première de l'étape source du flux Prefect
reel (`flux_reel.py`), en amont de la production UGC.

- **Sonde de travail** : job Nomad `canari-instaloader` (une fois par jour, heure de Toronto, tour). Il télécharge avec
  Instaloader un post vidéo public dans un dossier jetable et ne pousse le battement Gatus `canari-instaloader` en vert
  que s'il y a un `.mp4` de plus de 100 ko ET un fichier de légende, datés du passage ; sinon rouge avec la raison. Quand
  Instagram bloque l'anonyme (mur anti-robot, 401/429) ou qu'Instaloader vieillit, le téléchargement échoue : c'est
  exactement la panne que la sonde doit voir (rouge honnête), celle qui arrête la chasse aux virales. Script
  `roles/verite/files/instaloader_canari.py` (logique `verdict` et `choisir_identite` testées red/green,
  `tests/test_instaloader_canari.py` ; Instaloader appelé en sous-processus, jamais importé — testable sans Instaloader
  ni réseau) ; script + jeton Gatus posés dans la variable Nomad du job par `taches/instaloader_canari_jeton.yml`.
  Paquet Instaloader figé (pip `instaloader==4.14.1`, annoté Renovate) installé au démarrage du conteneur
  `python:3.12-slim` déjà présent sur la tour.
- **Identifiants au coffre (runtime seulement)** : la sonde lit `ig_user` / `ig_pass` dans
  `secret/data/fournisseurs/instaloader` par l'identité de charge Nomad (JWT, `auth/jwt-nomad/login` role `instaloader`,
  lecture seule), **même patron que coffre-web** — aucun secret dans l'image ni dans le job, le mot de passe n'est jamais
  journalisé (noms de champs et longueurs seulement). Identifiants présents → session authentifiée (sources
  login-gated) ; absents → téléchargement anonyme du post public.
- **SLO** : `slo/instaloader.yaml` (`instaloader/instaloader-travail`, part du temps où le canari est vert), déclaré dans
  `verite_slo`. Fiche `docs/SLO_MODULES.json` #178 : `preuve.travail` branchée sur le SLO Sloth
  (`[["instaloader","instaloader-travail"]]`, lève le plafond 4.0 « preuve à poser ») ; `preuve.canari` corrigée de
  `max_over_time(...[1h])` (illisible : fenêtre 1 h < cadence 24 h) vers `last_over_time(...[26h])` (dead-man, fenêtre >
  cadence), sans toucher `sli_requete` ni baisser aucun seuil.
- **Fenêtre 26 h** (fiche) : endpoint externe Gatus `canari-instaloader` en dead-man 26 h
  (`roles/gatus_preuves/templates/56-modules.yaml.j2`).

**Plafond honnête 4.x (pas 5) tant que deux gestes d'Ocyan manquent**, donc aucun affaiblissement de SLI pour « passer » :
1. déposer `ig_user` / `ig_pass` dans `secret/data/fournisseurs/instaloader` (coffre) ;
2. appliquer au vault vivant, par le job `openbao-administration`, la policy `lire-instaloader`
   (`path "secret/data/fournisseurs/instaloader" { capabilities = ["read"] }`) et le rôle `instaloader`
   (`bound_claims { nomad_job_id = "canari-instaloader" }`, `token_policies ["nomad-taches","lire-instaloader"]`,
   `bound_audiences ["openbao"]`). Le bloc `initialize` d'`openbao.nomad.hcl` n'est pas touché (il ne rejoue qu'au
   bootstrap) : le rôle s'ajoute au vault vivant, comme le rôle coffre-web.

Tant que ces deux gestes manquent, la sonde tourne en **anonyme** : elle prouve le téléchargement public (vraie
fonction), pas le login-gated. Réversible : un job Nomad + un script + un SLO ; aucun service permanent, aucune donnée
touchée, `openbao.nomad.hcl` intact.
