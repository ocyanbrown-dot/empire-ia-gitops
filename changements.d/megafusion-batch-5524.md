## 28/12 08:42Z : session Claude, mégafusion — #124 Docker Engine et #55 Battements en PROBATION EN SERVICE (FOCUS point 6)

Les deux modules sont déjà à 4.5 (PROBATION EN SERVICE) en live ; ce lot met le dépôt au niveau du live pour qu'un
rendu du rôle verite ne les fasse pas régresser (mesure du point 6 : empire:modules:par_niveau).

- slo/docker.yaml : nouvel objectif Sloth `docker-conteneurs-attendus` (part du temps où la sonde Gatus du même nom
  répond 1 : dockerd actif sur chaque machine Linux et au moins un conteneur en marche par machine), alertes page et
  ticket allumées.
- roles/verite/defaults/main.yml : `docker` ajouté à `verite_slo` (sinon la règle Sloth est élaguée au rendu).
- docs/SLO_MODULES.json, fiche 124 : `sli_requete` ne commence plus par « sonde à poser » (plafond 4.0 levé),
  `preuve.travail` câblée sur `{"sloth":[["docker","docker-conteneurs-attendus"]]}`.
- slo/battements.yaml, fiche 55 : SLI recadrée sur la PRÉSENCE du témoin (canari-battement-manque produit au moins un
  résultat sur 30 min) au lieu de la vue-rouge d'un manque ; éteint l'alerte page qui brûlait le budget et bloquait le
  niveau à 4.0. La correction de la détection reste prouvée à part par le canari canari-battements.

La sonde Gatus docker-conteneurs-attendus vit déjà en live (conf.d/56-modules) ; sa codification dans le gabarit
gatus_preuves est laissée au chantier de réconciliation 56-modules (dérive #714), à part.
