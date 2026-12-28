## 28/12 12:05Z : mégafusion, Trivy (#114) poussé EN SERVICE (FOCUS point 6)

Module 114 (Trivy, inventaire des bibliothèques + failles connues) codifié de 1.0 vers PROBATION EN SERVICE (4.5),
sur un vrai scan prouvé en live (empire_trivy_rc=0, empire_trivy_composants>0, frais). Aucun secret, aucune dépendance
Ocyan ; choix techniques sous [D-37].

Il plafonnait à 1.0 : aucune mesure Trivy n'arrivait dans Prometheus (le rapport JSON mourait dans l'allocation
éphémère), `preuve.travail` restait `a_poser`, `sli_requete` commençait par « sonde à poser ». Corrigé :

- `nomad/jobs/trivy.nomad.hcl` : tâche poststop `releve-metriques` (python3 stdlib, raw_exec) qui lit le rapport JSON
  du scan dans le dossier partagé de l'allocation et écrit 4 mesures node_exporter textfile (empire_trivy_rc,
  _dernier_scan_horodatage, _composants, _vulnerabilites). Le poststop est NON destructeur : un scan évincé/préempté
  (rapport absent ou vide) n'écrase PAS le dernier bon relevé (il quitte en 0). Scan allégé `--pkg-types os`
  (paquets du système, lecture dpkg sans parcours du disque) : rapide, termine avant toute préemption.
- `slo/trivy.yaml` : SLO Sloth `trivy/trivy-inventaire` (SLI par machine = rc 0 ET inventaire frais < 26 h ET
  non vide ; objectif 99,0 ; alertes burn-rate page+ticket).
- `docs/SLO_MODULES.json` (fiche 114) : `preuve.travail={"sloth":[["trivy","trivy-inventaire"]]}`, trio
  installe/demarre/repond sur empire_trivy_*, `sli_requete`/`verificateur` réécrits, `sonde_slo=slo-trivy`.
- `roles/verite/defaults/main.yml` : `verite_slo` += `trivy` (sinon le SLO est élagué au rendu).
- `roles/node_exporter/tasks/main.yml` : pré-crée `empire_trivy.prom` (appartient à godadmin) sur chaque machine,
  pour que le poststop puisse l'écrire (dossier du collecteur à root, comme empire_gitleaks.prom).
- `nomad/jobs/trivy.nomad.hcl` : contrainte RAM >= 6 Go (memory.totalbytes). CORRIGE #736 : Trivy (raw_exec, sans
  plafond mémoire dur) avait atteint ~1,1 Gio sur une machine de 2,6 Gio et figé l'agent Nomad de portable1 le 23/12
  (14 ModuleDescend). On écarte désormais par ATTRIBUT (jamais une machine nommée, [R-18]) les machines trop petites :
  tour (16 Gio), VPS (8 Gio), portable_linux (21 Gio) passent ; les portables batterie (2,6–3,5 Gio) sont sautés.

Live à la codification : `empire:module:niveau{numero="114"}`=4.5, illisible=0, scan tour rc=0 (1088 paquets OS).
Note : au démarrage du SLO, un scan préempté avait brièvement écrit rc=1, contaminant le budget et déclenchant une
fausse alerte burn-rate ; silence Alertmanager posé le temps que les fenêtres courtes se vident (l'alerte burn-rate
se résorbe seule, Trivy étant sain). Le poststop non destructeur empêche toute récidive. Dépôt == live.
