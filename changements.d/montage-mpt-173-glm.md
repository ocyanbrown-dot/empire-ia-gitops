## 31/12 : #173 Montage MPT — le canari écrit le script par GLM (sujet → script → montage complet) (FOCUS point 6)

Suite de #173 (PR #977, #980). La PR #980 fournissait un script par défaut au canari parce que j'avais conclu, à tort,
que « la passerelle LLM n'est pas joignable hors du VPS » et que GLM était en 503. En réalité la porte LLM **est**
joignable depuis la tour : le tunnel `glm-vers-tour` expose agentgateway (voie OpenAI) en `127.0.0.1:25798`, et le
modèle **`glm-5-3-uncensored`** avec l'appelant **`manuel`** répond (HTTP 200). Ce qui était en panne, c'est le modèle
`glm-5-3-flash-uncensored` (402, facturation — domaine d'Ocyan, hors sujet) et l'URL de maillage `100.64.0.1:5798`
(refusée partout — agentgateway ne lie que `127.0.0.1`). Le front « sujet → script par LLM » que #980 renvoyait à plus
tard **est donc allumé maintenant**, sans attendre.

- **Vraie entrée métier UGC complète** : le canari `canari-montage-mpt` écrit désormais lui-même le **SCRIPT à partir du
  SUJET** par GLM (`POST {LLM_DOOR}/chat/completions`, modèle `glm-5-3-uncensored`, en-tête `X-Porte-Appelant: manuel`),
  puis monte **ce script écrit par le LLM** → voix Edge-TTS + sous-titres + assemblage ffmpeg → court **vertical**. C'est
  la chaîne entière de la machine à argent UGC prouvée de bout en bout : **sujet → script (GLM) → vidéo**.
- **Le niveau ne dépend jamais du LLM** : si la porte ne répond pas, le canari retombe sur un script par défaut
  (`MPT_SCRIPT`) et le montage reste prouvé — le SLO `montage-mpt-travail` mesure le **montage**, pas la disponibilité de
  GLM. Un incident de porte GLM ne fait donc pas chuter #173 ; il est visible ailleurs (module 24, domaine Hermes).
- **Code** : `roles/verite/files/mpt_canari.py` — `script_via_glm(door, modele, appelant, sujet)` (appel porte, voie
  OpenAI) et `extraire_script(reponse)` (extraction pure du texte d'une réponse `/chat/completions`). `main()` tente GLM
  puis se replie, et journalise `SCRIPT_SOURCE=glm|defaut`. Tests red/green : `test_extraire_script_openai`,
  `test_extraire_script_vide_si_malforme`, `test_script_via_glm_ecrit_depuis_le_sujet` (http faux : vérifie l'URL
  `/v1/chat/completions`, le modèle, l'en-tête appelant et le **sujet réel transmis au modèle**). Service, ffmpeg, ffprobe
  et porte appelés en effet, jamais importés — testable sans eux ni réseau.
- **Job** : `nomad/jobs/canari-montage-mpt.nomad.hcl` — `LLM_DOOR=http://127.0.0.1:25798/v1`, `LLM_MODELE=glm-5-3-uncensored`,
  `LLM_APPELANT=manuel`. Le canari tourne sur la tour, qui atteint la porte par le tunnel ; aucune clé externe.

Réversible : trois variables d'environnement + un chemin de repli ; aucune donnée touchée, aucun nœud épinglé, la porte
LLM (domaine Hermes) n'est pas modifiée.

Refs #342
