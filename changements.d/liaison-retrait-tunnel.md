# Retrait du tunnel autossh VPS→tour (liaison service any-to-any)

FOCUS point 3 — liaison service any-to-any, aucun appareil exclu.

Refs : #1027

Le passage `prefect-vers-tour` (tunnel autossh `--user` du VPS qui rendait `127.0.0.1:4200`
= serveur Prefect de la tour) était le dernier passe-passe de la liaison Prefect. Le maillage
le remplace intégralement : `prefect-server` s'annonce sur `${meta.maillage_ip}:4200` (PR #1028)
et tous les consommateurs — workers linux/vps/conteneur (PR #1031) puis eau, hermes_plugins,
production_flux, prefect_worker, verite et les sondes Gatus (PR #1032) — lisent l'adresse par
`nomadService "prefect-server"`. Prouvé en direct : les sondes passent par `100.64.0.2` depuis
chaque nœud, le worker du VPS est direct via le maillage (plus par le tunnel).

Ce retrait est donc un « repointer-avant-retirer » : la liaison est déjà sur l'autoroute, on
débranche le détour.

- `roles/prefect_serveur` : l'unité `--user` `prefect-vers-tour.service` n'est plus créée ; elle
  est arrêtée, **sauvegardée** dans `~/sauvegardes/systemd/prefect-vers-tour.service.avant-8c`
  (`force: false`, jamais écrasée), retirée puis masquée par les mêmes boucles que les anciennes
  unités Prefect. Zéro-perte, réversible : démasquer + restaurer la copie.
- Gabarit `roles/prefect_serveur/templates/prefect-vers-tour.service.j2` retiré ; ligne
  correspondante retirée de `ci/regles/hors_nomad_a_migrer.txt` (la liste ne peut que descendre).
- Module 21 du registre passé en `écarté` (retrait approuvé par Ocyan) ; sa sonde Gatus
  `tunnel-prefect-vps`, son SLO Sloth `slo/tunnel-prefect-vps.yaml` et son entrée dans
  `roles/verite` (liste `verite_slo`) sont retirés, ainsi que la ligne du test
  `tests/test_sondes_modules_lot1.py`.
- `ci/regles/preuves_reponse_seule.txt` : `21 autossh` retiré (la liste figée ne peut que
  descendre ; la fiche écartée n'a plus de preuve « réponse seule »).
