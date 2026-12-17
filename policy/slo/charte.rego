# Charte des statuts (docs/CHARTE_STATUTS.md, Ocyan 17/12 14:34 UTC) : chaque SLO du dépôt porte la fiche complète.
# Sans fiche complète, un module ne peut pas dépasser RÉPOND ; la CI refuse donc toute fiche incomplète.
package main

import rego.v1

champs := ["raison_d_etre", "mission", "question_live", "type", "objectif", "sli_requete", "slo_seuil",
	"fenetre", "verificateur", "canari", "sens_attendu", "proprietaire", "depend_de"]

types := {"cadencé", "événementiel", "garde", "secours"}

annot := object.get(input, ["metadata", "annotations"], {})

deny contains msg if {
	input.kind == "SLO"
	some c in champs
	v := object.get(annot, c, "")
	trim_space(v) == ""
	msg := sprintf("%s : champ « %s » vide ou absent (charte des statuts)", [input.metadata.name, c])
}

deny contains msg if {
	input.kind == "SLO"
	some c in champs
	lower(trim_space(object.get(annot, c, ""))) == "à définir"
	msg := sprintf("%s : champ « %s » encore « à définir » (charte des statuts)", [input.metadata.name, c])
}

deny contains msg if {
	input.kind == "SLO"
	not annot.type in types
	msg := sprintf("%s : type « %v » hors charte (cadencé, événementiel, garde, secours)", [input.metadata.name, object.get(annot, "type", "")])
}

# Le vérificateur n'est jamais le module lui-même ni Hermes.
deny contains msg if {
	input.kind == "SLO"
	v := lower(object.get(annot, "verificateur", ""))
	some interdit in ["hermes", lower(input.spec.service)]
	startswith(trim_space(v), interdit)
	msg := sprintf("%s : vérificateur « %s » = le module ou Hermes (interdit par la charte)", [input.metadata.name, annot.verificateur])
}

# garde, secours et événementiel : un canari est obligatoire.
deny contains msg if {
	input.kind == "SLO"
	annot.type != "cadencé"
	startswith(lower(trim_space(object.get(annot, "canari", ""))), "aucun")
	msg := sprintf("%s : type %s sans canari (obligatoire sauf cadencé)", [input.metadata.name, annot.type])
}
