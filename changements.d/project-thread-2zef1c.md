## 17/12 21:50Z : session charte, la charte en place pour de bon et Renovate réglé (FOCUS point 4, FOCUS point 6)

Charte (issue #45, Ocyan 17/12 21:12Z « IL LE FAUT ») :
- docs/SLO_MODULES.json : les 192 modules décidés sans fiche ont maintenant leur fiche complète (13 champs de la charte).
  Total : 210 modules décidés sur 210 à fiche complète. Chaque fiche nomme sa sonde réelle quand elle existe, sinon
  « sonde à poser : <nom> » avec ce qu'elle lit ; vérificateur toujours Gatus ou le Prometheus de la tour ; canari pour
  chaque module garde, secours ou événementiel. sens_attendu ramené aux mots de la charte (hausse, baisse, cible).
- policy/registre/fiche.rego : Conftest refuse un module décidé sans fiche complète, un type ou un sens hors charte,
  un canari absent hors cadencé, un vérificateur qui est le module ou Hermes. ci/verifs.sh vérifie qu'un échantillon
  fautif est bien refusé.
- compte_modules.py : etat/vrai_compte.txt dit « Modules décidés à fiche complète : N sur 210 ».
Une fiche complète ne rend aucun module EN SERVICE : il faut encore sa sonde verte (session modules, issue #20).

Renovate (issue #46) :
- renovate.json : plus d'attente du lundi (âge minimal de 3 jours gardé), chaque PR cite « Refs #2 », Renovate fusionne
  lui-même seulement quand toutes les barrières sont vertes, majeures comprises ; jobs Nomad et group_vars annotés
  « # renovate: » couverts.
