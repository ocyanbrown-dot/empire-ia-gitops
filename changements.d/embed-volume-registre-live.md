### Embedder portable1 : volume persistant + registre live (vérité auto-affirmée) — FOCUS point 3 (l'eau : chaque appareil reçoit sa part) et point 6 (modules EN SERVICE selon la charte)

- `nomad/jobs/ollama-embed.nomad.hcl` : **converti en job système — un embedder par appareil Linux toujours allumé**
  (portable1-4 + elitebook ; exclus : la tour saturée et le VPS, F-18). Chacun écoute sur SON `${meta.maillage_ip}:11434`
  (jamais 0.0.0.0). `OLLAMA_NUM_PARALLEL=2` (elitebook ×2, Ocyan 23/12). Volume docker nommé `ollama-embed-models`
  monté sur `/root/.ollama` : le modèle nomic-embed-text survit à tout redéploiement — fini le re-pull de ~274 Mo
  (qui coupait l'embedder et donc #364). Déployé en direct le 23/12 avec pré-pull du digest sur chaque nœud : dernière
  coupure, plus jamais ensuite. Aligne aussi l'image sur le digest épinglé (le live tournait encore `:latest` nu).
- `outils/registre_live.py` : générateur du registre des modules **100 % live**. N'écrit aucun fait : interroge
  `empire:module:niveau` sur Prometheus et rend une projection Markdown en lecture seule (en-tête GÉNÉRÉ-NE-PAS-ÉDITER).
  Première brique de l'architecture « le système s'affirme lui-même » : plus de registre écrit à la main qui périme.
  Régénérer : `outils/registre_live.py > etat/REGISTRE_LIVE.md`.

Comportement inchangé côté rôles Ansible (aucun `.py`/`.j2` de rôle touché) : un job Nomad et un outil hors-rôle.
