# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

entree(decision, dette) := {
	"decide_off": {"278": decision},
	"options_off": [{"cle": "x.md:stealth", "ligne": "278", "option": "stealth", "noms": ["stealth"], "source": "x.md"}],
	"dette": dette,
}

test_option_decidee_admise if {
	count(deny) == 0 with input as entree("mode `stealth` éteint", [])
}

test_option_en_dette_admise if {
	count(deny) == 0 with input as entree("", ["x.md:stealth"])
}

test_option_non_decidee_refusee if {
	count(deny) == 1 with input as entree("", [])
}

test_dette_perimee_refusee if {
	count(deny) == 1 with input as entree("mode `stealth` éteint", ["x.md:stealth"])
}
