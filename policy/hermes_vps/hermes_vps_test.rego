# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

jeu(hote) := {"name": "essai", "hosts": hote, "roles": [{"role": "hermes_config"}]}

test_hermes_sur_le_vps_admis if {
	count(deny) == 0 with input as jeu("vps")
}

test_hermes_sur_la_tour_refuse if {
	count(deny) == 1 with input as jeu("tour")
}
