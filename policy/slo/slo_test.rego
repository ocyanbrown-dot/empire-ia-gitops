# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

slo(alertes, objectif) := {
	"version": "prometheus/v1", "service": "essai",
	"slos": [{"name": "essai", "objective": objectif, "alerting": object.union({"name": "SloBudgetEssai"}, alertes)}],
}

test_objectif_complet_admis if {
	count(deny) == 0 with input as slo({"page_alert": {}, "ticket_alert": {}}, 99)
}

test_alerte_absente_refusee if {
	count(deny) == 1 with input as slo({"ticket_alert": {}}, 99)
}

test_alerte_eteinte_refusee if {
	count(deny) == 1 with input as slo({"page_alert": {"disable": true}, "ticket_alert": {}}, 99)
}

test_objectif_trop_bas_refuse if {
	count(deny) == 1 with input as slo({"page_alert": {}, "ticket_alert": {}}, 90)
}

test_autre_format_refuse if {
	count(deny) > 0 with input as {"version": "openslo/v1", "service": "essai", "slos": []}
}
