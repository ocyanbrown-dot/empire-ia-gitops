## 31/12 : #173 Montage MPT — le canari télécharge le rendu au chemin que le service annonce (FOCUS point 6)

Suite de #173 (PR #977, #980, #984). Témoignage en direct après #984 : le canari générait bien le script par GLM
(`SCRIPT_SOURCE=glm`, narration réelle écrite par `glm-5-3-uncensored`) **et le service montait bien la vidéo**
(1080×1920, audio, ~10 s, fichier de 306 Ko), mais l'étape de **téléchargement échouait en 404** → battement rouge.

**Cause racine** : `telecharger` demandait le rendu sous `GET {base}/api/v1/download/<chemin>` — un endpoint qui
n'existe pas dans cette version de MoneyPrinterTurbo (404 prouvé en direct). Le service renvoie dans la tâche
`videos=['/tasks/<id>/final-1.mp4']` et sert ce fichier en **statique à la racine** (`GET {hôte}/tasks/<id>/final-1.mp4`
→ 200, 306 Ko). Le canari ignorait le chemin que le service annonce lui-même et en fabriquait un autre.

- **Correctif (cause racine, pas contournement)** : nouvelle fonction pure `url_rendu(base, chemin_rel)` qui résout le
  chemin annoncé par la tâche contre l'adresse découverte par Nomad (racine du service, sans `/api/v1`, sans `//`).
  `telecharger` s'en sert. `roles/verite/files/mpt_canari.py`.
- **Preuve rouge-vert** : `test_url_rendu_chemin_statique_racine` + `test_telecharger_suit_le_chemin_du_service`
  (`tests/test_mpt_canari.py`) — échouent sur la base (ancien `/api/v1/download/<chemin>`), passent sur la tête.
- Le reste de la chaîne métier (sujet → script GLM → voix Edge-TTS → sous-titres → assemblage ffmpeg → court vertical)
  est inchangé : le canari pousse désormais vert sur la **vraie fonction complète**, de bout en bout.

Réversible : une fonction de résolution d'URL + un test ; aucune donnée touchée, aucun nœud épinglé.

Refs #342
