## 28/12 ~13:40Z : mégafusion, TruffleHog (#276) poussé EN SERVICE (FOCUS point 6)

Module 276 (TruffleHog, détection de secrets dans le CONTENU des fichiers de chaque machine Linux) codifié de 1.0
vers PROBATION EN SERVICE (4.5), sur un vrai passage prouvé en live (empire_trufflehog_rc=0, faux jeton témoin
détecté). Analogue direct de Trivy (#114, PR #822). Aucun secret au dépôt ; choix techniques sous [D-37]/[R-18].

Il plafonnait à 1.0 (illisible=2) : la preuve pointait une sonde Gatus `trufflehog-passage` sans aucune série, et
aucun job ne produisait de mesure. Corrigé :

- `nomad/jobs/trufflehog.nomad.hcl` (NOUVEAU) : job Nomad `sysbatch` périodique (chaque jour 04:15, heure de Toronto,
  `prohibit_overlap`, priorité 20 préemptible). Il lance `trufflehog filesystem` sur une **LISTE BLANCHE** bornée = la
  vraie surface de fuite (`/etc`, le dépôt `~/empire-ia`, `~/.config`), `--force-skip-binaries --concurrency 2
  --no-verification` ; `exclusions.txt` retire en plus `.git`/caches et, par SÉCURITÉ, les familles Hermes/GLM (TABOU)
  à l'intérieur de ces chemins (de toute façon inaccessibles à godadmin non-root).
  **Anti-saturation (priorité d'Ocyan) + TABOU** : on NE scanne PAS tout `/`. Scanner `/` lisait des blobs binaires
  énormes — base TSDB Prometheus (I/O sur les données *live* → `context deadline exceeded`), venvs pipx/uv,
  sauvegardes `.tgz` dont **une de Hermes (TABOU)**, et le FS Windows `/mnt/c` monté sur portable_linux — ce qui
  faisait grimper la charge de la tour à ~19 sans rien apporter (les secrets vivent dans les variables Nomad, jamais
  dans ces dépôts de données). La liste blanche borne le passage à ~75 Mo : charge tour retombée à ~4 pendant le scan,
  et aucune donnée TABOU lue. Tâche `poststop` `releve-metriques`
  (python3 stdlib) qui écrit 4 mesures node_exporter textfile (empire_trufflehog_rc, _dernier_scan_horodatage,
  _trouves, _temoin_trouve). **NON destructeur** : si le passage n'a pas fini (rc absent) OU si le faux jeton témoin
  n'est pas détecté, il n'écrit rien (garde le dernier bon relevé — leçon clobber Trivy #822).
  **Preuve de métier** : un faux jeton témoin inerte (format GitHub PAT invalide, aucun appel réseau) est planté et
  scanné à part ; empire_trufflehog_temoin_trouve=1 prouve que le binaire LIT et DÉTECTE vraiment sur la machine.
- `slo/trufflehog.yaml` : SLO Sloth `trufflehog/trufflehog-travail` (SLI par machine = rc 0 ET passage frais < 26 h ;
  objectif 99,0 ; alertes page+ticket).
- `docs/SLO_MODULES.json` (fiche 276) : `preuve.installe/demarre/repond` recâblés sur empire_trufflehog_*, `canari`
  = faux jeton témoin (empire_trufflehog_temoin_trouve==1), `sli_requete`/`verificateur`/`slo_seuil`/`fenetre`
  réécrits (ne commencent plus par une sonde absente). `preuve.travail` était déjà `{"sloth":[["trufflehog","trufflehog-travail"]]}`.
- `roles/node_exporter/tasks/main.yml` : pré-crée `empire_trufflehog.prom` (godadmin:root) sur chaque machine.
- Contrainte RAM `memory.totalbytes >= 6 Go` (par ATTRIBUT, jamais par nom, [R-18]) : écarte les portables batterie
  (2,6–3,5 Gio) ; tour (16), VPS (8), portable_linux (21) passent. Corrige la classe de panne #736.

Live à la codification : `empire:module:niveau{numero="276"}`=4.5, illisible=0, passage tour rc=0 + témoin détecté.
TruffleHog lit le contenu (plus lourd que Trivy/dpkg) d'où `--concurrency 2` + liste blanche bornée + préemptible.
Dépôt == live. (Le VPS n'a pas de passage — classe leger/cpu saturée — ; la porte 4.5 ne dépend que de la tour.)
