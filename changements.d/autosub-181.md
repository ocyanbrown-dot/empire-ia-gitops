# Module 181 auto-subtitle jusqu'à EN SERVICE

Sous-titres automatiques des vidéos poussés jusqu'à EN SERVICE, par leur vraie logique métier (audio parlé → sous-titres
horodatés contenant les mots dits), pas « healthy/200 ». Implémentation officielle retenue (choix technique [D-37]) :
**faster-whisper** (CTranslate2) modèle **Whisper tiny int8**, sur la **tour**, dans un venv dédié. Le dépôt amont
`m1guelpf/auto-subtitle` (non maintenu depuis 2024) n'est qu'un mince CLI autour de Whisper+ffmpeg ; la logique métier se
prouve avec Whisper officiel direct, sans ce wrapper.

**Vrai métier prouvé (vraie entrée → vraie sortie)** : un job Nomad raw_exec `canari-autosub` (toutes les 6 h, heure de
Toronto, sur la tour, Python du venv officiel `autosub`) transcrit une fixture audio à **parole connue** (extrait du
discours public de J. F. Kennedy, domaine public, 16 kHz mono) et ne pousse le battement Gatus `sous-titres-canari`
**vert que si la transcription contient la phrase témoin (« ask not what your country ») ET qu'au moins un segment porte
un horodatage (start < end)** — un vrai sous-titre, pas un `.srt` vide ni du bruit ni le mauvais contenu ; sinon rouge
tout de suite, avec la raison. Gatus (VPS) lit ce battement, Prometheus le scrape → SLO `auto-subtitle-travail`
(slo/auto-subtitle.yaml, Sloth), fenêtre 26 h (dead-man).

**100 % hors-ligne et déterministe** : le modèle tiny (4 fichiers, sommes SHA-256 figées — `preprocessor_config.json`
n'existe pas pour ce modèle, faster-whisper le déduit de `config.json`) et la fixture sont posés par le rôle
`outils_utilisateur`, chargés en `local_files_only` (aucun appel HF, aucun jeton). La fixture est lue par la bibliothèque
standard `wave` et passée à `transcribe()` en tableau numpy : **pas de PyAV ni de ffmpeg** (av 19 casse faster-whisper
1.2.1 sur le chemin fichier ; passer un tableau l'évite). Faisabilité vérifiée en direct sur la tour (i5-3470, sans
AVX2/FMA) : imports sans erreur, transcription exacte en ~1,5 s.

Pièces du lot, sur le modèle éprouvé de librosa (#180) :
- `roles/outils_utilisateur` : venv dédié `~/.local/share/venvs/autosub` (faster-whisper==1.2.1), modèle tiny téléchargé
  une fois et vérifié par somme, fixture copiée — posés seulement sur la tour (`autosub_ici: true`, play tour).
- `roles/verite/files/autosub_canari.py` : la sonde. La logique de vérification (`verdict`) n'utilise que la bibliothèque
  standard (testable hors ligne, sans faster-whisper) ; la transcription est importée paresseusement.
- `tests/test_autosub_canari.py` : preuve rouge-vert [F-16] (échoue sur main, script absent ; passe ici).
- `nomad/jobs/canari-autosub.nomad.hcl` + `taches/autosub_canari_jeton.yml` : le job et la pose de son script + jeton
  Gatus dans la variable Nomad `nomad/jobs/canari-autosub` (le gabarit d'un job ne lit aucun fichier de l'hôte,
  hashicorp/nomad #11902) — source unique = le dépôt.
- `slo/auto-subtitle.yaml` (ajouté à `verite_slo`), endpoint Gatus `sous-titres-canari` (battement 26 h), fiche
  docs/SLO_MODULES.json passée en direct (sli_requete sans « sonde à poser », `preuve.travail` branchée sur l'objectif
  Sloth).

La transcription est faite par l'outil officiel ; la sonde ne fait que fournir l'entrée, déclencher et juger — une preuve
de travail, pas de logique maison. Réversible : `autosub_ici` par défaut `false`, un venv isolé, un job batch de ~10 s
toutes les 6 h ; aucune donnée touchée. Refs #994.

FOCUS point 6 : un module décidé de plus poussé jusqu'à EN SERVICE, vers le chapitre terminé (tous les modules EN SERVICE).
