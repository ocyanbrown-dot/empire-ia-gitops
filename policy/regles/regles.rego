# Chaque règle d'Ocyan a un test (Ocyan 17/12 18:18Z). Entrée : le JSON que « ci/regles/regles.py extraire » tire de
# docs/FOCUS.md, docs/RAPPELS.md et du tableau de docs/REGLES_TESTS.md. Refusé : une ligne de règle sans identifiant,
# un identifiant sans ligne dans le tableau, une ligne du tableau dont l'identifiant n'est plus dans les règles, un test
# introuvable dans le dépôt, un identifiant repris sur deux règles qui ne se suivent pas. Une règle « sans test » n'est
# pas refusée : elle est dite en avertissement à chaque CI, honnêtement.
package main

import rego.v1

ids_regles := {id | some r in input.regles; some id in r.ids}

ids_table := {l.id | some l in input.table}

deny contains msg if {
	some r in input.regles
	count(r.ids) == 0
	msg := sprintf("%s ligne %d : règle sans identifiant [F-NN] ou [R-NN] : « %s »", [r.fichier, r.ligne, r.texte])
}

deny contains msg if {
	some r in input.regles
	count(r.ids) > 1
	msg := sprintf("%s ligne %d : plusieurs identifiants sur une seule règle %v", [r.fichier, r.ligne, r.ids])
}

deny contains msg if {
	some id in ids_regles
	not id in ids_table
	msg := sprintf("%s : règle sans test, aucune ligne dans docs/REGLES_TESTS.md", [id])
}

deny contains msg if {
	some id in ids_table
	not id in ids_regles
	msg := sprintf("%s : ligne du tableau docs/REGLES_TESTS.md sans règle de ce nom dans FOCUS.md ou RAPPELS.md", [id])
}

deny contains msg if {
	some l in input.table
	not l.resolu
	msg := sprintf("%s : test « %s » introuvable ou mal classé : %s", [l.id, l.test, l.detail])
}

# Un même identifiant peut couvrir deux paragraphes qui se suivent (la phrase d'Ocyan puis la règle), jamais deux
# règles éloignées : sinon une nouvelle règle pourrait se cacher sous l'identifiant d'une règle déjà testée.
deny contains msg if {
	some id in ids_regles
	idx := [r.index | some r in input.regles; id in r.ids]
	count(idx) != (max(idx) - min(idx)) + 1
	msg := sprintf("%s : identifiant repris sur des règles qui ne se suivent pas (lignes %v)", [id, [r.ligne | some r in input.regles; id in r.ids]])
}

warn contains msg if {
	some l in input.table
	l.categorie == "sans test"
	msg := sprintf("%s : SANS TEST, %s", [l.id, l.quoi])
}
