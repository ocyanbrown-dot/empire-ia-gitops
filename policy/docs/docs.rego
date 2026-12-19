# Une seule version de chaque règle (Ocyan 19/12 19:10Z, docs/FOCUS.md [F-32]) : « enlève les informations qui sont
# périmées, qui te mélangent ». Entrée : le JSON de « ci/regles/regles.py extraire » (champ documents : docs/*.md,
# CLAUDE.md, AGENTS.md). Refusé : un ancien plafond du VPS (25 % ou 30 %, « $30 max ») ou l'ancien « écart sous
# 30 points », écrit hors des mots d'Ocyan entre « ». Plafonds en vigueur : VPS 55 %, tour et portables 85 % ([F-18]).
package main

import rego.v1

anciens := [
	`(?i)\bVPS\b[^.;:]{0,25}?\b(sous|<|en bas de|en dessous de|max|maximum|plafond de|plafond à|limite de|limite à)\s*(25|30)\s?%`,
	`(?i)\bVPS\b[^.;:]{0,12}?\b(25|30)\s?%\s*max`,
	`(?i)écart[^.;]{0,25}?\b30 points`,
	`(?i)\$30 max`,
]

# Texte d'un document sans les mots d'Ocyan cités entre « » : les anciens chiffres n'y restent que comme ses paroles.
propre(texte) := regex.replace(regex.replace(texte, `\s+`, " "), `«[^»]*»`, "« »")

deny contains msg if {
	some doc in input.documents
	some motif in anciens
	some trouve in regex.find_n(motif, propre(doc.texte), -1)
	msg := sprintf("%s : ancien plafond du VPS « %s » ; en vigueur : VPS 55 %%, tour et portables 85 %% (docs/FOCUS.md [F-18], [F-32])", [doc.fichier, trouve])
}
