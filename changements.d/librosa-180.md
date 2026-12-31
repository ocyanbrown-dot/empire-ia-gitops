## 31/12 : #180 librosa — module d'analyse audio poussé à EN SERVICE par sa sonde canari (FOCUS point 5)

[F-05] (zéro maison) : librosa est le remplaçant officiel de la pièce maison `tempo_librosa*` (docs/PIECES_MAISON.md)
qui calcule le rythme des montages UGC. Ce lot le rend **mesurable de l'extérieur** — la condition pour qu'il passe
EN SERVICE selon la charte et que la pièce maison puisse ensuite sortir ([F-17]).

**Vrai métier prouvé (vraie entrée → vraie sortie)** : un job Nomad raw_exec `canari-librosa` (toutes les 6 h, heure de
Toronto, sur la tour, avec le Python du venv officiel librosa) synthétise un clip de clics à **128 BPM** avec
`librosa.clicks`, puis mesure son tempo avec `librosa.beat.beat_track`. Il ne pousse le battement Gatus
`canari-librosa` **vert que si le tempo mesuré est à 2 près de 128 ET qu'au moins un battement est trouvé** ; sinon
rouge tout de suite, avec la raison. Gatus (VPS) lit ce battement, Prometheus le scrape → SLO `librosa-travail`
(slo/librosa.yaml, Sloth), fenêtre 26 h (dead-man).

**Pourquoi 128 BPM et pas 120 (honnêteté de la cible, pas tolérance élargie)** : l'estimateur de tempo de librosa 0.11
cale ses réponses sur une grille logarithmique (…, 123.05, **129.20**, 136.0, …). Un clip à 128 BPM y tombe à 129.20
(écart +1.20, dans ±2) ; un clip à 120 tomberait à 117.45 (écart −2.55, **hors** ±2). 128 BPM est aussi le tempo
court-format canonique (UGC/TikTok). La cible colle donc à la fois à la résolution réelle de l'outil et au métier :
la tolérance de ±2 n'est **pas** élargie, c'est la cible qui est juste. (Mesuré en direct deux fois avant la PR :
128 → 129.20 BPM, 61 battements.)

Pièces du lot, sur le modèle éprouvé de Scrapling (#278) :
- `roles/outils_utilisateur` : venv dédié `~/.local/share/venvs/librosa` (librosa==0.11.0, numpy/scipy/numba/soundfile
  tirés en dépendances), posé seulement sur la tour (`librosa_ici: true`, play tour).
- `roles/verite/files/librosa_canari.py` : la sonde. La logique de vérification (`tempo_ok`) n'utilise que la
  bibliothèque standard (testable hors ligne, sans librosa) ; la synthèse + l'estimation sont importées paresseusement.
- `tests/test_librosa_canari.py` : preuve rouge-vert [F-16] (échoue sur main, script absent ; passe ici).
- `nomad/jobs/canari-librosa.nomad.hcl` + `taches/librosa_canari_jeton.yml` : le job et la pose de son script + jeton
  Gatus dans la variable Nomad `nomad/jobs/canari-librosa` (le gabarit d'un job ne lit aucun fichier de l'hôte,
  hashicorp/nomad #11902) — source unique = le dépôt, dès le départ (pas de pose à la main).
- `slo/librosa.yaml`, sonde Gatus `canari-librosa` (roles/gatus_preuves), fiche docs/SLO_MODULES.json mise à jour
  (120 → 128 BPM, sonde « à poser » → sonde vivante, `preuve.travail` branchée sur l'objectif Sloth).

À terme, la tâche tempo du flux Prefect reel appellera ce même venv à la place de la pièce maison ; cette PR établit
d'abord la preuve de métier du module, condition de son passage EN SERVICE.

Réversible : `librosa_ici` par défaut `false`, un venv isolé, un job batch de ~1 min toutes les 6 h ; aucune donnée
touchée.

Refs #351
