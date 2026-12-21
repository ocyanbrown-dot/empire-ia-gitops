# Échantillons fixes de cette politique, joués par « conftest verify » (ci/verifs.sh echantillons) quand elle change :
# un bon qui passe, un fautif refusé, sans relire le dépôt ([R-28], issue #697).
package main

import rego.v1

bonne := {
	"numero": 1, "module": "essai", "decision": "décidé", "raison_d_etre": "a", "mission": "b", "question_live": "c",
	"type": "garde", "objectif": "d", "sli_requete": "e", "slo_seuil": "f", "fenetre": "g", "verificateur": "Gatus",
	"canari": "faute injectée chaque heure", "sens_attendu": "cible", "proprietaire": "ocyan", "depend_de": "rien",
}

fiche(champs) := {"modules": [object.union(bonne, champs)]}

test_fiche_complete_admise if {
	count(deny) == 0 with input as fiche({})
}

test_mission_a_definir_refusee if {
	count(deny) == 1 with input as fiche({"mission": "à définir"})
}

test_statut_ecrit_a_la_main_refuse if {
	count(deny) == 1 with input as fiche({"statut": "x"})
}

test_garde_sans_canari_refusee if {
	count(deny) == 1 with input as fiche({"canari": "aucun"})
}

test_hermes_verificateur_refuse if {
	count(deny) == 1 with input as fiche({"verificateur": "Hermes"})
}

test_type_et_sens_hors_charte_refuses if {
	count(deny) == 2 with input as fiche({"type": "x", "sens_attendu": "x"})
}
