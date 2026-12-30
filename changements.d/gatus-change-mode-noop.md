## Gatus : change_mode noop sur identity et passerelle (FOCUS point 3)

Refs #913.

Le job Nomad `gatus` (VPS) avait `change_mode = "restart"` sur le bloc `identity{}` « passerelle » et sur le
template `secrets/passerelle.env`. À chaque reconnexion du client Nomad du VPS, le jeton de workload identity est
ré-émis → ces deux blocs se re-rendent → redémarrage du conteneur Gatus (exit 255). Or Gatus n'appelle AUCUN
modèle : il ne lit jamais `NOMAD_TOKEN_passerelle` ni `OPENAI_*`/`ANTHROPIC_*`.

Chaque redémarrage vidait les métriques en mémoire `gatus_results_endpoint_success` → ~19 modules devenaient
illisibles et leur `empire:module:niveau` s'effondrait (sawtooth).

Correctif : `change_mode = "noop"` sur `identity{}` et `passerelle.env` (aucun effet fonctionnel pour Gatus,
idiome déjà utilisé dans `nomad/jobs/prefect-worker.nomad.hcl`). `bascule.env` (porte `GATUS_TOKEN` et les sources
de montage, contenu statique) reste `restart`.

Mesures AVANT (Prometheus tour) :
- `changes(process_start_time_seconds{job="gatus"}[24h])` = 3 (2 sur 6 h)
- `count(gatus_results_endpoint_success)` : 227, chute à 113 à chaque redémarrage (~50 % des sondes)
- `min_over_time(empire:module:niveau[3h])` : #28→1, #31→1, #74→1, #99→1, #332→1 ; #17/#23/#24/#26/#38/#52/#104/#108/#121/#334→2

Témoin de succès (après déploiement par le réconciliateur) : `changes(process_start_time_seconds{job="gatus"}[6h])` → 0 ;
la jauge cesse de s'effondrer ; `min_over_time(empire:module:niveau[3h])` des modules touchés tient ≥ 4,5 ; #268 reste 5.
