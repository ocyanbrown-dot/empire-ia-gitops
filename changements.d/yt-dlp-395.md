## 30/12 : #395 yt-dlp en service — extraction vidéo pour la chasse aux virales (FOCUS point 6)

yt-dlp (yt-dlp/yt-dlp, Unlicense) amené de niveau 1 (fiche « à définir ») à EN SERVICE avec vraie logique
métier prouvée : yt-dlp résout une vidéo de plateforme en métadonnées et **formats téléchargeables** — la
matière première de la chasse aux virales (production UGC, PLAN_PRODUCTION étape 1).

- **Moteur** : le binaire officiel `yt-dlp` passe sous GitOps. Il était posé à la main dans `~/.local/bin` ;
  le rôle `outils_utilisateur` l'installe désormais comme les autres binaires (`outils_binaires`,
  version figée `2026.12.12` annotée Renovate, somme SHA-256 vérifiée à côté par `yt_dlp_sha256_version`).
  Reproductible, vérifié, monté par Renovate — plus d'outil qui vieillit hors du dépôt.
- **Sonde de travail** : job Nomad raw_exec `canari-yt-dlp` (toutes les 6 h, heure de Toronto, tour,
  `user=godadmin`). Il demande à yt-dlp les métadonnées de la vidéo canari `archive.org/details/BigBuckBunny_124`
  (domaine public, permanente, sans mur anti-robot ni connexion) avec `--dump-single-json` (**métadonnées
  seules, aucun téléchargement répété du média** : honnête et respectueux), et ne pousse le battement Gatus
  `canari-yt-dlp` en vert que si le titre contient « Big Buck Bunny » ET qu'il y a au moins un format
  téléchargeable ET une durée réelle ; sinon rouge avec la raison. Quand un extracteur casse (la plateforme
  change, yt-dlp vieillit), l'extraction échoue : c'est exactement la panne que la sonde doit voir.
  Script `roles/verite/files/ytdlp_canari.py` (logique `extraction_ok` testée red/green,
  `tests/test_ytdlp_canari.py` ; yt-dlp appelé en sous-processus, jamais importé — testable sans yt-dlp ni
  réseau), script + jeton Gatus posés dans la variable Nomad du job par `taches/ytdlp_canari_jeton.yml`.
- **SLO** : `slo/yt-dlp.yaml` (`yt-dlp/yt-dlp-travail`, part du temps où le canari est vert), déclaré dans
  `verite_slo`. Fiche `docs/SLO_MODULES.json` #395 écrite en entier : `sli_requete` décrit la sonde vivante
  (lève le plafond 4.0), `preuve.travail` branchée sur le SLO Sloth.
- **Fenêtre 26 h** (fiche) : endpoint externe Gatus `canari-yt-dlp` en dead-man 26 h.

Réversible : un job Nomad + un script + une entrée de binaire vérifié ; aucun service permanent, aucune
donnée touchée.
