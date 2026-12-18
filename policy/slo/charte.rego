# Charte des statuts (docs/CHARTE_STATUTS.md) et règle d'Ocyan 18/12 18:13Z (« toutes les options et toutes les
# fonctionnalités d'un module doivent toutes être activées ») : chaque objectif de slo/ est au format natif de Sloth
# (prometheus/v1, slok/sloth) avec ses alertes page et ticket allumées. La fiche de la charte (raison d'être, mission,
# vérificateur, canari) vit dans docs/SLO_MODULES.json et est contrôlée par policy/registre.
package main

import rego.v1

deny contains msg if {
	input.version != "prometheus/v1"
	msg := sprintf("%v : format « %v », attendu prometheus/v1 (format natif de Sloth)", [object.get(input, "service", "?"), object.get(input, "version", "")])
}

deny contains msg if {
	count(object.get(input, "slos", [])) == 0
	msg := sprintf("%v : aucun objectif sous slos", [object.get(input, "service", "?")])
}

deny contains msg if {
	some s in input.slos
	not startswith(object.get(object.get(s, "alerting", {}), "name", ""), "SloBudget")
	msg := sprintf("%v : alerting.name doit commencer par SloBudget (lu par Gatus slo-<service>-alertes)", [s.name])
}

deny contains msg if {
	some s in input.slos
	some genre in ["page_alert", "ticket_alert"]
	a := object.get(s, "alerting", {})
	not genre in object.keys(a)
	msg := sprintf("%v : alerte « %s » de Sloth absente (fonction qui dort)", [s.name, genre])
}

deny contains msg if {
	some s in input.slos
	some genre in ["page_alert", "ticket_alert"]
	object.get(object.get(object.get(s, "alerting", {}), genre, {}), "disable", false) == true
	msg := sprintf("%v : alerte « %s » de Sloth éteinte sans raison écrite", [s.name, genre])
}

# 14,4 fois le budget au-dessus de 1 : l'alerte page ne peut jamais partir, elle dormirait.
deny contains msg if {
	some s in input.slos
	14.4 * (1 - (s.objective / 100)) >= 1
	msg := sprintf("%v : objectif %v %% trop bas, l'alerte page de Sloth ne peut jamais partir", [s.name, s.objective])
}
