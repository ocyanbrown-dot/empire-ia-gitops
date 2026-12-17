# Anti-glissement, couche 1 (Ocyan 17/12 17:15 « ce que je veux c'est que ça glisse pas justement ») : refuser AVANT
# la mise en place ce qui a déjà fait glisser le passage. Cause mesurée le 17/12 : six rôles relisaient les index apt
# à chaque passage (apt update_cache sans cache_valid_time), le passage complet montait à 28 min et le VPS à 95 %.
package main

import rego.v1

modules_apt := {"apt", "ansible.builtin.apt"}

deny contains msg if {
	walk(input, [chemin, tache])
	is_object(tache)
	some m in modules_apt
	args := object.get(tache, m, null)
	is_object(args)
	object.get(args, "update_cache", false) == true
	not "cache_valid_time" in object.keys(args)
	msg := sprintf("tâche « %v » : apt update_cache sans cache_valid_time, les index seraient relus à chaque passage (eau)", [object.get(tache, "name", chemin)])
}
