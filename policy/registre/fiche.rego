# Charte des statuts (docs/CHARTE_STATUTS.md, Ocyan 17/12 14:34 UTC ; « IL LE FAUT », 17/12 21:12 UTC, issue #45) :
# chaque module décidé du registre porte sa fiche complète dans docs/SLO_MODULES.json. Un module décidé sans fiche
# complète est refusé par la CI : on ne peut plus ajouter ni garder au registre un module sans raison d'être, mission,
# SLO, vérificateur indépendant et canari. Même règle que fiche_manquante() de roles/ansible_pull/files/compte_modules.py.
package main

import rego.v1

champs_fiche := [
	"raison_d_etre", "mission", "question_live", "type", "objectif", "sli_requete", "slo_seuil",
	"fenetre", "verificateur", "canari", "sens_attendu", "proprietaire", "depend_de",
]

types_fiche := {"cadencé", "événementiel", "garde", "secours"}

sens_fiche := {"hausse", "baisse", "cible"}

decide(m) if startswith(object.get(m, "decision", ""), "décidé")

vide(v) if trim_space(sprintf("%v", [v])) == ""

vide(v) if lower(trim_space(sprintf("%v", [v]))) == "à définir"

deny contains msg if {
	some m in input.modules
	decide(m)
	some c in champs_fiche
	not c == "canari"
	vide(object.get(m, c, ""))
	msg := sprintf("module %v (%v) décidé : champ « %s » vide ou « à définir », fiche incomplète (charte des statuts)", [m.numero, m.module, c])
}

deny contains msg if {
	some m in input.modules
	decide(m)
	not object.get(m, "type", "") in types_fiche
	msg := sprintf("module %v (%v) décidé : type « %v » hors charte (cadencé, événementiel, garde, secours)", [m.numero, m.module, object.get(m, "type", "")])
}

deny contains msg if {
	some m in input.modules
	decide(m)
	not object.get(m, "sens_attendu", "") in sens_fiche
	msg := sprintf("module %v (%v) décidé : sens_attendu « %v » hors charte (hausse, baisse, cible)", [m.numero, m.module, object.get(m, "sens_attendu", "")])
}

# garde, secours et événementiel : un canari est obligatoire ; seul un module cadencé peut s'en passer.
deny contains msg if {
	some m in input.modules
	decide(m)
	m.type != "cadencé"
	c := lower(trim_space(sprintf("%v", [object.get(m, "canari", "")])))
	some absent in ["à définir", "aucun"]
	startswith(c, absent)
	msg := sprintf("module %v (%v) décidé, type %v : canari absent (obligatoire sauf cadencé)", [m.numero, m.module, m.type])
}

deny contains msg if {
	some m in input.modules
	decide(m)
	m.type != "cadencé"
	vide(object.get(m, "canari", ""))
	msg := sprintf("module %v (%v) décidé, type %v : canari absent (obligatoire sauf cadencé)", [m.numero, m.module, m.type])
}

# Le vérificateur n'est jamais le module lui-même ni Hermes.
deny contains msg if {
	some m in input.modules
	decide(m)
	v := lower(trim_space(sprintf("%v", [object.get(m, "verificateur", "")])))
	some interdit in ["hermes", lower(trim_space(sprintf("%v", [object.get(m, "module", "?")])))]
	startswith(v, interdit)
	msg := sprintf("module %v (%v) décidé : vérificateur « %s » = le module ou Hermes (interdit par la charte)", [m.numero, m.module, m.verificateur])
}
