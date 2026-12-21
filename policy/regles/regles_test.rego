# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

regle(ids) := {"fichier": "docs/FOCUS.md", "ligne": 1, "texte": "règle", "ids": ids}

ligne(id) := {"id": id, "test": "essai", "categorie": "statique", "quoi": "", "resolu": true, "detail": ""}

test_regle_avec_son_test_admise if {
	count(deny) == 0 with input as {"regles": [regle(["F-01"])], "table": [ligne("F-01")]}
}

test_regle_sans_identifiant_refusee if {
	count(deny) == 1 with input as {"regles": [regle([])], "table": []}
}

test_regle_sans_test_refusee if {
	count(deny) == 1 with input as {"regles": [regle(["F-01"])], "table": []}
}

test_ligne_orpheline_refusee if {
	count(deny) == 1 with input as {"regles": [], "table": [ligne("F-98")]}
}

test_test_introuvable_refuse if {
	count(deny) == 1 with input as {"regles": [regle(["F-01"])], "table": [object.union(ligne("F-01"), {"resolu": false})]}
}
