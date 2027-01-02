## 01/01 : #54 Registre CAPA + dérive — le mécanisme qui MESURE la couverture (FOCUS point 6)

Module #54 amené de niveau 1 (décidé, illisible 2, rien bâti) à un mécanisme qui MESURE et ÉMET,
jumeau de derive-reference (#48). derive-reference joint les sélecteurs des preuves ↔ les séries
live ; ce relevé joint, sur une fenêtre, les **sondes Gatus rouges > 24 h** ↔ les **lignes de
docs/CAPA.md**. Une sonde restée rouge plus de 24 h sans ligne CAPA reliant sa cause et son
correctif est une **dérive non documentée** : elle existe, personne ne l'a reliée à une classe
corrigée. Ce relevé la rend **VISIBLE** comme métrique (SIGNALE, ne force rien).

- **Décision de sémantique (issue #1067, tranchée par le lead)** : EN SERVICE de ce garde = le
  **mécanisme qui MESURE la couverture existe et ÉMET**, PAS « couverture == 0 ». La fiche d'avant
  exigeait une sonde VERTE (« 0 rouge sans CAPA après 24 h »), impossible sans **fabriquer** (36
  vraies dérives non documentées) ou une **liste d'exception fourre-tout** — les deux interdits par
  la charte. La VIE du mécanisme (il tourne, émet, frais, classe juste) est le vrai signal ; le
  nombre de non-couvertes devient un **backlog VISIBLE** (`empire_capa_non_couvertes`), jamais un
  gate du niveau, jamais fabriqué.
- **Moteur** : `outils/derive_capa.py` (module canonique importable, fonctions PURES testées, aucun
  eval/exec) + job Nomad périodique `nomad/jobs/capa-couverture.nomad.hcl` (batch TOUR, 15 min,
  raw_exec). Il lit le catalogue des sondes de l'API Gatus (`/api/v1/endpoints/statuses`) ET la
  fenêtre « rouge depuis 24 h » de Prometheus (`max_over_time(gatus_results_endpoint_success[24h]) == 0`,
  seule source avec 24 h d'historique — l'API Gatus ne garde qu'un court relevé), joint les rouges
  (hors « attendu rouge ») aux lignes CAPA, puis écrit dans le collecteur textfile de node_exporter
  de la tour : `empire_capa_rc`, `empire_capa_dernier_calcul_horodatage` (fraîcheur),
  `empire_capa_rouges`, `empire_capa_attendu_rouge`, `empire_capa_couvertes`,
  `empire_capa_non_couvertes`, `empire_capa_canari`, et le détail `empire_capa_non_couverte{sonde,groupe}`.
  Logique UNIQUE du dépôt, exécutée depuis le clone du réconciliateur (vérité DÉPLOYÉE), importée
  telle quelle par `tests/test_derive_capa.py` : pas de copie, pas de dérive du détecteur sur
  lui-même (même invariant verrouillé que derive-reference).
- **Canari métier** (`empire_capa_canari`) : le job émet 1 seulement si, sur un scénario synthétique,
  il classe un rouge > 24 h **SANS** ligne CAPA en « non couverte », un rouge **AVEC** ligne CAPA en
  « couverte » et ignore une verte ; 0 dès que la classification casse. Vraie entrée → vraie sortie,
  sans toucher le live ni fabriquer aucune ligne CAPA.
- **« Attendu rouge » énuméré, jamais fourre-tout** (issue #1067 point 2) : les 3 canaris/témoins
  rouges par design (`preuve-canari`, `canari-jauge-figee`, `temoin-corps-faux`) et les 8 sondes
  Hermès dormant par décision (service TABOU [D-43]) sont exclus du décompte **et émis à part**
  (`empire_capa_attendu_rouge`, jamais cachés). Mesuré live le 01/01 : **47 rouges, 11 attendus,
  0 couvertes, 36 non-couvertes** — exactement les 36 vraies dérives non documentées de #1067.
- **Matchage CAPA DRY** (issue #1067 point 3a) : une ligne de `docs/CAPA.md` relie une sonde par un
  marqueur optionnel `sonde:<nom>` (lu des LIGNES DE TABLEAU seulement, jamais la prose). Garde le
  check de classe `t_capa_classe` (5 cases, garde inchangée). **Aucune ligne n'est ajoutée pour
  forcer le vert.**
- **SLO** : `slo/capa.yaml` (`capa/capa-couverture`) mesure la **VIE DU MÉCANISME** — `rc == 0` ET
  frais (< 75 min) ET `canari == 1` —, **jamais** `non_couvertes == 0`. Déclaré dans `verite_slo`.
  Fiche #54 réécrite en entier : `sli_requete` décrit le relevé vivant (lève le plafond 4.0),
  `preuve.travail` branchée sur le SLO Sloth, `preuve.canari` sur `empire_capa_canari` (règle 9
  respectée : aucun `=~` en preuve).
- **Illisible-safe** (pilier auto-guérison) : alerte `CapaReleveMuet` (regles_verite.yml.j2) si le
  relevé est absent ou périmé > 1 h — un détecteur mort en silence devient visible.

Réversible : un job Nomad + un module + un SLO + une alerte ; aucun service permanent, aucune donnée
touchée, aucune contrainte de placement non justifiée ([F-25] respecté).

Refs #1067
