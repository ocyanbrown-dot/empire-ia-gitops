# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

reglages(origine) := {
	"hermes_plugins_paliers_admis": ["official", "verified"],
	"hermes_plugins_actifs": [{"nom": "temoin", "origine": origine}],
}

test_plugin_officiel_admis if {
	count(deny) == 0 with input as reglages("catalog:official")
}

test_plugin_community_refuse if {
	count(deny) == 1 with input as reglages("catalog:community")
}

test_plugins_non_declares_refuses if {
	count(deny) > 0 with input as {}
}
