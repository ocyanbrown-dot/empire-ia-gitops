# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

entree_apt(args) := [{"name": "index apt", "ansible.builtin.apt": args}]

test_apt_avec_cache_admis if {
	count(deny) == 0 with input as entree_apt({"update_cache": true, "cache_valid_time": 3600})
}

test_apt_sans_cache_refuse if {
	count(deny) == 1 with input as entree_apt({"update_cache": true})
}
