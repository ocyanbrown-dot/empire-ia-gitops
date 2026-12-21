# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

adresse(ip) := {"adresses": [{"fichier": "x.yml", "ligne": 1, "ip": ip}]}

test_adresse_du_maillage_admise if {
	count(deny) == 0 with input as adresse("100.64.0.2")
}

test_adresse_publique_refusee if {
	count(deny) == 1 with input as adresse("203.0.113.10")
}
