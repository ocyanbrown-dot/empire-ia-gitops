### Intégration : une preuve vérifie le travail, pas seulement la réponse (charte, niveau 5 condition b)

## 19/12 03:45Z : session Claude, charte des statuts et preuve de Prometheus (FOCUS point 6)

Règle du 19/12 03:19Z, après la preuve slo-prometheus restée verte alors que le portable n'avait aucune mesure de CPU.

- docs/CHARTE_STATUTS.md, niveau 5 condition b : « Une preuve vérifie le travail, pas seulement la réponse : une preuve
  qui vérifie seulement que le module répond (statut 200, up, ready, health) prouve RÉPOND, jamais EN SERVICE ».
  hermes_config la recopie dans SOUL.md de Hermes et les fichiers de règles des agents (sonde charte-chargee).
- ci/regles/regles.py, test preuve_travail (4 échantillons fautifs) : la phrase dans la charte ; définition testable
  d'une preuve « réponse seule » (RE_SIGNAL_VIE sans RE_SIGNAL_TRAVAIL dans sli_requete) ; liste figée
  ci/regles/preuves_reponse_seule.txt (3 fiches : 21 autossh, 332 node-exporter, 362 prefect-exporter), qui ne peut que
  descendre ; objectif « mesure des machines » de Prometheus ; sonde slo-<service> qui juge le pire objectif.
- slo/prometheus.yaml : 2e objectif prometheus-mesure-des-machines (part des machines de machine:plafond_cpu:pourcent
  sans machine:cpu_travail:pourcent, 99 %), testé par promtool (outils/tests_prometheus/sloth_prometheus.yml) : portable
  sans mesure = 1/3 d'erreur, sonde slo-prometheus à 0 ; les trois mesurées = sonde à 1.
- roles/verite/templates/57-verite.yaml.j2 : sonde slo-<service> en min(...) (avant : result[0], le premier objectif
  rendu seulement ; concerne Prometheus et l'eau, trois objectifs).
- docs/SLO_MODULES.json : fiche 357 Prometheus (mission, question live, objectif, sli_requete, vérificateur, dépendances).
- docs/PIECES_MAISON.md : ligne eau_mesure* (etat/eau.txt), remplacée par la page Backstage avec le plugin Prometheus et
  les alertes de brûlure Sloth de slo/eau.yaml vers ntfy ; retirée dans le lot où ce remplaçant est prouvé (issue #232).
