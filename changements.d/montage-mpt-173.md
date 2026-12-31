## 31/12 : #173 MoneyPrinterTurbo en service — moteur de montage vidéo pour la machine UGC (FOCUS point 6)

MoneyPrinterTurbo (« Montage MPT », harry0703/MoneyPrinterTurbo) amené de niveau 1 (fiche « à poser ») vers EN SERVICE
avec vraie logique métier prouvée : **un sujet devient un court vertical fini** (script écrit par la passerelle LLM
interne, voix Edge-TTS, sous-titres, assemblage ffmpeg) — l'étape montage de la machine à argent UGC
(PLAN_PRODUCTION, chaîne Reel [F-11]).

- **Moteur** : service API FastAPI sous Nomad, pilote docker, image officielle GHCR `ghcr.io/harry0703/moneyprinterturbo`
  figée par empreinte (`1.3.14@sha256:ff4d674…`, annotée Renovate). `nomad/jobs/montage-mpt.nomad.hcl`. **Sans état,
  sans contrainte de nœud** : spread le place sur le nœud le plus libre (FOCUS point 3, « l'eau coule » — un nouveau
  module va là où il y a de la place, pas d'office sur la tour), **port dynamique en réseau hôte** (aucun conflit), le
  canari le retrouve par la découverte de services de Nomad. Les rendus vivent dans le disque éphémère de l'alloc.
- **LLM sans coût externe** : la config `config.toml` (rendue par Nomad) branche `llm_provider=openai` sur la passerelle
  interne via la **route naturelle** (`openai_base_url` = nomadVar `nomad/jobs`, http://100.64.0.1:5798/v1 ; clé = jeton
  signé par Nomad `NOMAD_TOKEN_passerelle` ; alias `glm-flash`). Voix **Edge-TTS** (gratuit, sans clé), sous-titres
  fournisseur `edge` (pas de Whisper, aucun modèle téléchargé), `ffmpeg` de l'image.
- **Sonde de travail** : job Nomad raw_exec `canari-montage-mpt` (toutes les 6 h, heure de Toronto, tour,
  `user=godadmin`). Il **synthétise** un petit clip vertical avec ffmpeg (matière source "local", **aucune dépendance
  réseau pour la matière**), le téléverse au service, demande un montage (`POST /videos`, source "local", sujet réel),
  attend la fin, télécharge le rendu et ne pousse le battement Gatus `canari-montage-mpt` en vert que si ffprobe voit un
  flux vidéo **vertical (hauteur > largeur, 9:16)** ET un flux **audio** ET une **durée réelle** ; sinon rouge avec la
  raison. Quand le moteur casse (passerelle LLM, Edge-TTS, ffmpeg), le montage échoue : c'est exactement la panne que la
  sonde doit voir. Script `roles/verite/files/mpt_canari.py` (logique `montage_ok`/`tache_terminee`/
  `extraire_chemin_video` testée red/green, `tests/test_mpt_canari.py` ; service, ffmpeg et ffprobe appelés en effet,
  jamais importés — testable sans eux ni réseau). Script + jeton Gatus posés dans la variable Nomad du job par
  `taches/mpt_canari_jeton.yml`.
- **Zéro maison ([F-05], `ci/regles/pieces_depot.txt`)** : `mpt_canari.py` est une **sonde de preuve** (comme
  `ytdlp_canari.py` et `scrapling_canari.py` déjà inscrits), pas un module remplaçant un outil officiel : elle ne fait
  que **piloter** le service officiel MoneyPrinterTurbo et vérifier son résultat. Aucun outil officiel ne « prouve » le
  métier d'un autre module à sa place.
- **SLO** : `slo/montage-mpt.yaml` (`montage-mpt/montage-mpt-travail`, part du temps où le canari est vert). Fiche
  `docs/SLO_MODULES.json` #173 écrite : `sli_requete` décrit la sonde vivante `canari-montage-mpt` (lève le plafond 4.0),
  `preuve.travail` branchée sur le SLO Sloth, `preuve.canari` nommée.
- **Fenêtre 26 h** (fiche) : endpoint externe Gatus `canari-montage-mpt` en dead-man 26 h.

**Pexels (vidéos stock, flux /videos de production)** : une clé **gratuite**, **optionnelle**, dans la variable Nomad
`nomad/jobs/montage-mpt` (clé `pexels_api_key`). Le canari n'en dépend PAS (il passe par une source "local"). Avec la
clé, le flux de production va chercher du vrai stock ; sans elle, le service tourne et le métier est quand même prouvé.

Réversible : un service Nomad sans état + un job canari + un script de sonde ; aucune donnée touchée, aucun nœud épinglé.

Refs #342
