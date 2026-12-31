# Pannes connues — module 173 MoneyPrinterTurbo (« Montage MPT »)

Service `nomad/jobs/montage-mpt.nomad.hcl` + sonde `nomad/jobs/canari-montage-mpt.nomad.hcl`.

- **L'image démarre la WebUI, pas l'API.** Le CMD par défaut de l'image lance Streamlit (8501). Le job force
  `command=python3 args=["main.py"]` pour obtenir l'API FastAPI sur `listen_port`. Si on voit Streamlit et pas
  `/docs`, vérifier cet override.

- **config.toml.** Rendu par Nomad en `local/config.toml`, monté sur `/MoneyPrinterTurbo/config.toml`. L'app ne
  recopie l'exemple que si le fichier est absent : comme il est monté, elle garde le nôtre. `listen_port` vient de
  `NOMAD_PORT_api` (port dynamique) — ne pas coder un port en dur.

- **LLM.** `llm_provider=openai`, `openai_base_url` = passerelle (nomadVar `nomad/jobs`, 100.64.0.1:5798/v1), clé =
  jeton signé `NOMAD_TOKEN_passerelle`, modèle `glm-flash`. Si le script n'est pas généré (tâche en échec « failed to
  generate video script »), vérifier que la passerelle répond à `glm-flash` sur `/v1/chat/completions` depuis le nœud
  où tourne l'alloc (service non épinglé : il peut être sur n'importe quel nœud).

- **Edge-TTS.** Voix gratuite sans clé, mais exige une sortie HTTPS vers Microsoft. Pas de voix = vérifier l'egress du
  nœud.

- **Pexels.** Le flux `/videos` « pexels » de production exige une clé (gratuite) dans la variable Nomad
  `nomad/jobs/montage-mpt` (clé `pexels_api_key`). Le **canari** n'en a PAS besoin : il passe par une source « local »
  (clip synthétisé par ffmpeg). Un canari rouge n'est donc jamais causé par l'absence de clé Pexels.

- **Canari.** raw_exec sur la tour (ffmpeg/ffprobe du module 47, tunnel Gatus 127.0.0.1:18090). Il résout l'adresse du
  service par `GET /v1/service/montage-mpt` (découverte Nomad). Si « service introuvable », l'alloc du service n'est pas
  encore saine. Budget d'attente du montage : 600 s ; un rendu plus long = rouge « expiré » (augmenter le budget ou
  raccourcir le script via `paragraph_number`).

- **Ressources.** moviepy/ffmpeg sont gourmands : le service est taillé cpu 3000 / mem 3072 (max 4096). Un rendu qui
  manque de mémoire est tué (OOM) → canari rouge. GPU : aucun (Edge-TTS, pas de Whisper).
