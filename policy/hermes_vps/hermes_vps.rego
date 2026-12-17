# Règle [F-01] (docs/FOCUS.md, Ocyan 17/12 15:22) : « Hermes reste sur le VPS. Son cerveau est un seul processus
# permanent sur le VPS. » Test « hermes_vps » (docs/REGLES_TESTS.md) : dans site.yml, un jeu qui applique un rôle hermes*
# (liste roles, import_role ou include_role) vise seulement l'hôte vps. Un jeu qui le pose sur la tour, le portable ou
# « all » est refusé avant toute machine.
package main

import rego.v1

modules_role := {"ansible.builtin.import_role", "ansible.builtin.include_role", "import_role", "include_role"}

role_hermes(r) if {
	is_string(r)
	startswith(r, "hermes")
}

role_hermes(r) if {
	is_object(r)
	startswith(object.get(r, "role", object.get(r, "name", "")), "hermes")
}

hermes_dans(jeu) if {
	some r in object.get(jeu, "roles", [])
	role_hermes(r)
}

hermes_dans(jeu) if {
	walk(jeu, [_, v])
	is_object(v)
	some m in modules_role
	a := object.get(v, m, null)
	is_object(a)
	startswith(object.get(a, "name", ""), "hermes")
}

vise_le_vps(jeu) if jeu.hosts == "vps"

vise_le_vps(jeu) if jeu.hosts == ["vps"]

# Conftest découpe un fichier YAML qui est une liste : chaque jeu de site.yml arrive seul comme entrée.
jeux contains jeu if {
	is_object(input)
	jeu := input
}

jeux contains jeu if {
	is_array(input)
	some jeu in input
	is_object(jeu)
}

deny contains msg if {
	some jeu in jeux
	hermes_dans(jeu)
	not vise_le_vps(jeu)
	msg := sprintf("[F-01] jeu « %v » : un rôle hermes* vise « %v », pas seulement le VPS (Hermes reste sur le VPS)", [object.get(jeu, "name", "?"), object.get(jeu, "hosts", "?")])
}
