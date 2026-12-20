# Module 158, Conftest : aucune option éteinte sans décision d'Ocyan. Ocyan 16/12 21:45 « Je veux tout en service avec
# toutes les fonctionnalités en service », précisé 19/12 19:28 (heure de Toronto) « tout est activé sauf les
# fonctionnalités que j'ai vraiment dit qu'on gardait à off ».
# Entrée : outils/options_off.py --entree (options OFF des cartes docs/fonctionnalites et interrupteurs à false de la
# config des modules ; decide_off = colonne « Options décidées OFF par Ocyan » de docs/REGISTRE_MODULES.md ; dette =
# policy/options/dette_off.yaml, cliquet d'Ocyan du 19/12 qui ne peut que rétrécir).
# Barrière du dépôt (CI) seulement : rien n'est refusé sur les machines.
package main

import rego.v1

decidee(o) if {
	texte := lower(object.get(input.decide_off, o.ligne, ""))
	texte != ""
	some n in o.noms
	contains(texte, lower(n))
}

non_decidees contains o.cle if {
	some o in input.options_off
	not decidee(o)
}

deny contains msg if {
	some o in input.options_off
	not decidee(o)
	not o.cle in {d | some d in input.dette}
	msg := sprintf("%s : option « %s » à OFF sans décision d'Ocyan (ligne %v du registre, colonne « Options décidées OFF par Ocyan ») : l'allumer, ou Ocyan la décide OFF", [o.source, o.option, o.ligne])
}

deny contains msg if {
	some d in input.dette
	not d in non_decidees
	msg := sprintf("policy/options/dette_off.yaml : « %s » n'est plus une option OFF non décidée, retirer la ligne (le cliquet rétrécit)", [d])
}
