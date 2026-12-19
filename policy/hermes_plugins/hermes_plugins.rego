# Ocyan 19/12 07:49Z (plugins officiels de Hermes) et 16:01Z (« check tt ça ») : chaque plugin actif de Hermes, déclaré
# dans roles/hermes_config/defaults/main.yml (hermes_plugins_actifs), vient du catalogue officiel de Hermes à un palier
# admis (hermes_plugins_paliers_admis : official, verified), ou est une pièce maison citée par son issue en attente de
# son remplaçant ([F-27]). Tout autre plugin est refusé avant d'atteindre le VPS.
package main

import rego.v1

paliers := {p | some p in object.get(input, "hermes_plugins_paliers_admis", [])}

admis(p) if {
	startswith(p.origine, "catalog:")
	substring(p.origine, 8, -1) in paliers
}

admis(p) if {
	p.origine == "maison"
	regex.match(`^#[0-9]+$`, object.get(p, "issue", ""))
}

deny contains msg if {
	not input.hermes_plugins_actifs
	msg := "hermes_plugins_actifs absent : les plugins de Hermes ne sont pas déclarés au dépôt"
}

deny contains msg if {
	some p in input.hermes_plugins_actifs
	not admis(p)
	msg := sprintf("plugin de Hermes « %v » (origine « %v ») : ni catalogue officiel (%v), ni pièce maison citée par son issue", [object.get(p, "nom", "?"), object.get(p, "origine", "?"), concat(", ", paliers)])
}

deny contains msg if {
	count(paliers) == 0
	msg := "hermes_plugins_paliers_admis vide"
}

deny contains msg if {
	"community" in paliers
	msg := "palier community admis : seuls official et verified du catalogue de Hermes le sont"
}
