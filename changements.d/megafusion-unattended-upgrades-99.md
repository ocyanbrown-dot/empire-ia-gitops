## 28/12 ~14:40Z : mégafusion, unattended-upgrades (#99) poussé EN SERVICE (FOCUS point 6)

Module 99 (unattended-upgrades, correctifs de SÉCURITÉ du système sur la tour et le VPS) codifié de 1.0 vers
PROBATION EN SERVICE (4.5), sur un vrai relevé prouvé en live. Refs #508. Aucun secret au dépôt ; choix techniques
sous [D-37]/[R-18].

Il plafonnait à 1.0 (illisible=2) : la preuve pointait une sonde Gatus `correctifs-securite` sans aucune série, et
`preuve.travail` valait `a_poser`. Corrigé **SANS ordonnancer le moindre job Nomad** — c'est un câblage pur sur des
métriques node_exporter DÉJÀ exportées en prod, lues par Prometheus de la tour, par machine (tour + VPS) :

- `slo/unattended-upgrades.yaml` (NOUVEAU) : SLO Sloth `unattended-upgrades/unattended-upgrades-securite`. Le SLI
  passe en erreur si une machine n'a plus de passage apt frais (`apt_package_cache_timestamp_seconds`, âge ≥ 26 h =
  le passage quotidien d'unattended-upgrades ne tourne plus) OU a au moins un correctif de SÉCURITÉ en attente
  (`apt_upgrades_pending`, origine `-security`). Agrégé par `min` sur les deux machines ; objectif 99,0 ; alertes
  page + ticket. Sonde absente = aucune série = ILLISIBLE (règle 3), jamais vert par défaut.
- `docs/SLO_MODULES.json` (fiche 99) : `preuve.installe/demarre/repond` recâblés sur des métriques réelles —
  `node_systemd_unit_state{name="unattended-upgrades.service"...}` (service actif), `...{name="apt-daily-upgrade.timer"...}`
  (minuterie active), `(time() - apt_package_cache_timestamp_seconds) < 93600` (passage < 26 h), en forme `count(...)`
  à série unique (`copies: 2` force les deux machines). `preuve.travail` = `{"sloth":[["unattended-upgrades","unattended-upgrades-securite"]]}`.
  `sli_requete`/`verificateur`/`slo_seuil`/`fenetre`/`sonde_slo` réécrits (ne commencent plus par « sonde à poser » :
  porte de complétude levée). Module `cadencé`, canari `sans_objet` → 4.5 = 4.5t seul.
- `roles/verite/defaults/main.yml` : `unattended-upgrades` ajouté à `verite_slo` (sinon le SLO est élagué au prochain
  rendu complet du rôle verite).

**Anti-saturation (priorité d'Ocyan)** : aucun placement, aucun job, aucune RAM/CPU réservée. Le SLI lit
`apt_package_cache_timestamp_seconds` et `apt_upgrades_pending` déjà produites par le collecteur `apt` de
`prometheus-node-exporter-collectors` sur chaque machine. La leçon clobber #736 ne s'applique pas (rien n'est
ordonnancé, rien à contraindre par attribut). Périmètre strict tour + VPS via le label `machine=~"tour|vps"` (les
portables n'ont pas ce label → exclus d'office).

Live à la codification : `empire:module:niveau{numero="99"}`=4.5, illisible=0, degrade=0, `slo:sli_error:ratio_rate1h`
(unattended-upgrades-securite)=0, aucune alerte page en feu. Métier prouvé : les deux machines ont un passage apt
frais (< 2,3 h) et 0 correctif de sécurité en attente. Dépôt == live.
