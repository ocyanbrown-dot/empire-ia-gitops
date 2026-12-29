## prefect-server passe sous Nomad (FOCUS point 3) — Refs #903

Le serveur Prefect (API + base SQLite `~/.prefect/prefect.db`, ~0,96 Go) tournait encore comme unité systemd
user godadmin de la tour (rôle `prefect_serveur`), dernier gros service de `ci/regles/hors_nomad_a_migrer.txt`.
Il devient un job Nomad `raw_exec` (`nomad/jobs/prefect-server.nomad.hcl`) : **même binaire** `/home/godadmin/.local/bin/prefect`,
**même HOME**, donc **même base SQLite — aucune copie, aucune perte de données**. Épinglé sur la tour (la base y est),
il écoute `127.0.0.1:4200` comme avant : le worker et l'exporteur de la tour l'atteignent en local, le VPS par le
tunnel autossh `prefect-vers-tour` (#21).

Serveur à état (SQLite mono-écrivain) : la bascule est confiée au mécanisme central déjà éprouvé (play « Jobs Nomad »
de `site.yml` + `nomad_unites_remplacees` de `group_vars/all.yml`), comme `verite-blackbox`/`prometheus`/`alertmanager`.
Il **arrête l'ancienne unité systemd juste avant** de soumettre le job (jamais deux serveurs sur la même base, le verrou
SQLite refuse le second), attend que le service Nomad `prefect-server` (adresse `127.0.0.1`) s'inscrive puis que
`/api/health` réponde 200, et **ne masque l'ancienne unité qu'une fois le job servi** ; si le job ne sert pas, l'ancienne
unité reprend aussitôt (repli automatique, réessai au passage suivant). Le rôle `prefect_serveur` ne gère donc plus
l'unité du serveur sur la tour, et le gabarit `prefect-server.service.j2` est retiré (le job Nomad est la seule
définition). Le service sort de `ci/regles/hors_nomad_a_migrer.txt` (la liste ne fait que descendre).
