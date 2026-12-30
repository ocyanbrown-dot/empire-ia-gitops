## Module 269 Litestream : réplication SQLite sans perte VPS → tour — FOCUS point 6

Pousse le module 269 (« Litestream (SQLite sans perte) », issue #326) vers EN SERVICE : la durabilité des deux
bases SQLite du VPS devient un fait prouvé, pas une intention. Bases couvertes : ottoo.db (état de Hermes) et
data.db (la passerelle GLM agentgateway).

- **nomad/jobs/litestream.nomad.hcl** (service, VPS) : litestream 0.5.21 réplique les deux bases en continu en
  SFTP vers la tour (`10.77.0.5`, maillage WireGuard, clé `id_ed25519_tour` → `~/litestream-replicas/<base>`),
  valide la chaîne LTX toutes les 15 min et sert ses métriques sur `:9513`. L'état local de litestream (chaîne LTX
  non encore envoyée) est rangé en `meta-path` HORS des dossiers de Hermes et d'agentgateway
  (`~/litestream-meta/<base>`), pour ne rien écrire dans le dossier de données de la passerelle GLM. Une tâche
  prestart crée les dossiers meta (local) et les dossiers de réplique (sur la tour). Contrainte : VPS (les bases y sont).
- **nomad/jobs/canari-litestream.nomad.hcl** (batch périodique 6 h, VPS) : la sonde de travail. Pour CHAQUE base :
  `litestream restore -integrity-check full` tire la réplique depuis la tour et passe un PRAGMA integrity_check
  complet (code 0 exigé), la base restaurée n'est pas vide, et la validation LTX de litestream date de moins de 2 h.
  success=true seulement si les deux bases passent les trois tests ; pousse le battement Gatus
  `modules_litestream-restauration` → SLO `slo/litestream.yaml`.
- **roles/gatus_preuves/templates/56-modules.yaml.j2** : déclare le point externe `litestream-restauration`
  (7 h sans battement = rouge).
- **taches/canari_litestream_jeton.yml** + **site.yml** : rangent le jeton Gatus du canari dans la variable Nomad
  `nomad/jobs/canari-litestream` (jamais dans Git, jamais affiché), comme les autres canaris.

Effet connu et assumé (consentement d'Ocyan, 29/12 : « active tout ») : à l'attache, litestream crée deux tables de
service (`_litestream_seq`, `_litestream_lock`) DANS chaque base source ; le journal reste en WAL (déjà le cas pour
les deux). agentgateway n'y touche pas. Revert complet : arrêter le job, puis supprimer les dossiers `~/litestream-meta/*`
et `~/litestream-replicas/*`, et DROP les deux tables `_litestream_*` dans chaque source. (Confirmé empiriquement sur
une copie jetable ; sans `meta-path`, litestream écrirait un dossier `.<base>-litestream` À CÔTÉ de la source, dans le
dossier de la passerelle GLM — c'est pourquoi `meta-path` est posé hors de ces dossiers.)

Mode de panne à connaître : si la tour est injoignable longtemps, litestream continue de gérer la base source et empile
localement la chaîne LTX non envoyée sous `~/litestream-meta` (même partition que `data.db`, `/` du VPS à ~89 %). La
sonde rougit alors (réplication en panne), mais surveiller le disque du VPS reste nécessaire ; l'alerte disque
node_exporter/Gatus du VPS couvre cette partition.

Honnêteté (point 4, une seule réalité) : litestream ne publie aucune métrique d'âge de réplique. La sonde prouve que
la réplique SE RESTAURE en base intègre et que litestream valide activement sa chaîne LTX — pas un retard « < 10 s »
chiffré, qui serait inmesurable et donc une fausse preuve.

Refs #326
