# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

doc(texte) := {"documents": [{"fichier": "x.md", "texte": texte}]}

test_plafond_en_vigueur_admis if {
	count(deny) == 0 with input as doc("le VPS reste sous 55 % de CPU")
}

test_mots_d_ocyan_admis if {
	count(deny) == 0 with input as doc("Ocyan : « le VPS doit rester sous 30 % »")
}

test_ancien_plafond_refuse if {
	count(deny) == 1 with input as doc("le VPS reste sous 30 % de CPU")
}
