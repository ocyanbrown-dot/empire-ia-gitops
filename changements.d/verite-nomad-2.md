### Intégration : Prometheus et Alertmanager en jobs Nomad (FOCUS point 3, [R-21], [F-25])

## 19/12 03:40Z : session Claude, vérificateur lancé par Nomad, deuxième étape (FOCUS point 3)

Ocyan 19/12 02:32Z : « lancer aussi la mise en service de Backstage et de Prometheus… c'est mieux d'être lancé avec
Nomad. On veut pas loader encore une fois le VPS ».

- nomad/jobs/verite-prometheus.nomad.hcl : Prometheus 3.17.0 en raw_exec sur le binaire vérifié par le rôle verite, sur
  la tour (raison écrite : base TSDB prometheus-donnees, config 0600 et règles de Sloth), mêmes drapeaux, mêmes adresses
  et ports (127.0.0.1:9095 et 100.64.0.2:9095) pour tous ses lecteurs ; jamais sur le VPS.
- nomad/jobs/verite-alertmanager.nomad.hcl : Alertmanager 0.35.1 en raw_exec, sur la tour (raison écrite : silences et
  journal des envois alertmanager-donnees, config 0600 avec l'accès ntfy), mêmes drapeaux, 127.0.0.1:9093.
- Bascule par nomad_unites_remplacees (group_vars/all.yml) : ancienne unité arrêtée juste avant « nomad job run » (jamais
  deux Prometheus sur la même base ; le verrou de la base n'est jamais coupé), masquée quand le service Nomad du job
  répond sur /-/healthy, relancée sinon (le play rejoue au passage suivant).
- roles/verite ne pose plus aucune unité : la configuration changée est relue par /-/reload (Prometheus, Alertmanager,
  blackbox), le journal d'Alertmanager est lu dans son allocation Nomad. ci/regles/hors_nomad_a_migrer.txt passe de 17
  à 15 (A_MIGRER_MAX suit).
- Fonctions éteintes d'Alertmanager écrites avec leur raison (classic-mode, utf8-strict-mode, event-recorder,
  muted-alerts-in-nflog), inventaire de --enable-feature de la 0.35.1.
- Pannes connues : docs/erreurs_connues/verite.md lignes 14 à 19.
