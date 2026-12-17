# Charte des statuts, règle 0 : personne n'écrit un statut à la main. Le niveau est calculé par le vérificateur
# (compte_modules.py depuis Gatus). docs/SLO_MODULES.json ne porte donc aucun champ statut ou niveau.
package main

import rego.v1

interdits := {"statut", "status", "niveau", "en_service", "etat"}

deny contains msg if {
	some m in input.modules
	some k, _ in m
	lower(k) in interdits
	msg := sprintf("module %v (%v) : champ « %s » écrit à la main, interdit (charte règle 0)", [m.numero, m.module, k])
}
