### Intégration : blackbox_exporter et l'interface de Sloth en jobs Nomad (FOCUS point 3, [R-21], [F-25])

## 19/12 03:10Z : session Claude, vérificateur lancé par Nomad, première étape (FOCUS point 3)

Ocyan 19/12 02:32Z : « lancer aussi la mise en service de Backstage et de Prometheus… c'est mieux d'être lancé avec
Nomad. On veut pas loader encore une fois le VPS » ; « Ah oui, c'est ça, sloth ».

- nomad/jobs/verite-sloth.nomad.hcl : interface officielle de Sloth (sloth server), image ghcr.io/slok/sloth
  v0.16.0@sha256 (Renovate, même étiquette que sloth_version), aucune machine imposée : Nomad la place sur la tour ou le
  VPS (Docker), elle écoute sur l'adresse du maillage de sa machine (meta.maillage_ip posée par le play « Jobs Nomad »),
  Prometheus la trouve par nomad_sd_configs (job nomad-services, étiquette prometheus).
- nomad/jobs/verite-blackbox.nomad.hcl : blackbox_exporter 0.30.0 en raw_exec sur le binaire vérifié par le rôle, sur la
  tour (raison écrite : config secrète blackbox.yml et bout local du tunnel ntfy-vers-tour), mêmes adresse et port
  127.0.0.1:9115 pour tous ses lecteurs ; --config.enable-auto-reload, config vérifiée par --config.check.
- Play « Jobs Nomad » : nomad_unites_remplacees (group_vars/all.yml) ; ancienne unité arrêtée juste avant « nomad job
  run », masquée quand le service Nomad du job répond, relancée sinon (le play rejoue au passage suivant, passage_a_rejouer).
- roles/verite ne pose plus verite-blackbox.service ni verite-sloth.service ; ci/regles/hors_nomad_a_migrer.txt passe
  de 21 à 19 (A_MIGRER_MAX suit).
- Reste : Prometheus et Alertmanager (données sur la tour), PR suivante.
- Pannes connues : docs/erreurs_connues/verite.md lignes 5 à 13 (dont hashicorp/nomad #28813 : aucun bloc check).
