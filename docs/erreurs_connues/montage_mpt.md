# Pannes connues — module 173 MoneyPrinterTurbo (« Montage MPT »)

Service `nomad/jobs/montage-mpt.nomad.hcl` + sonde `nomad/jobs/canari-montage-mpt.nomad.hcl`.

- **L'image démarre la WebUI, pas l'API.** Le CMD par défaut de l'image lance Streamlit (8501). Le job force
  `command=python3 args=["main.py"]` pour obtenir l'API FastAPI sur `listen_port`. Si on voit Streamlit et pas
  `/docs`, vérifier cet override.

- **config.toml.** Rendu par Nomad en `local/config.toml`, monté sur `/MoneyPrinterTurbo/config.toml`. L'app ne
  recopie l'exemple que si le fichier est absent : comme il est monté, elle garde le nôtre. `listen_port` vient de
  `NOMAD_PORT_api` (port dynamique) — ne pas coder un port en dur.

- **LLM (écriture du script) = optionnel, et NON joignable hors du VPS (31/12).** `llm_provider=openai`,
  `openai_base_url` = passerelle (nomadVar `nomad/jobs`, 100.64.0.1:5798/v1), clé = `NOMAD_TOKEN_passerelle`, modèle
  `glm-flash`. MAIS agentgateway n'écoute que sur `127.0.0.1:5798` du VPS : aucun autre nœud ne le joint par le maillage
  (testé : tour et portable_linux → connexion refusée). La porte LiteLLM de maillage `100.64.0.1:4000` répond mais
  réserve `glm-flash` à une liste blanche « ghost » (403 « appelant hors de la liste de ghost ») et GLM renvoie 503.
  C'est la couche de routage LLM de Hermes + un incident GLM, PAS un bug du module — d'où « failed to generate video
  script » quand on laissait le LLM écrire. **Correctif : le canari FOURNIT le script** (`video_script`, env
  `MPT_SCRIPT`) → MoneyPrinterTurbo saute le LLM et prouve le vrai montage (voix + sous-titres + assemblage). Le front
  « sujet → script » s'allumera tout seul quand la passerelle sera joignable hors VPS et le module ajouté à la liste
  « ghost » (lot Hermes). Un canari rouge n'est donc plus causé par le LLM.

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

- **Canari 404 alors que le montage est fini (02/01).** Le service sert le rendu en `/tasks/<id>/final-1.mp4` (racine) et
  en `/api/v1/download/<id>/final-1.mp4` ; `/<id>/final-1.mp4` et `/api/v1/download/tasks/...` donnent 404. Deux correctifs
  croisés (#982, #985) avaient perdu « tasks/ ». Garde : test_chemin_extrait_de_la_tache_puis_telecharge.
