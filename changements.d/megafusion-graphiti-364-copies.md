## 28/12 09:12Z : session Claude, mégafusion — #364 Graphiti, copies 2→1 (fiche correcte) (FOCUS point 6)

La preuve.installe de #364 lit UNE seule sonde logique (`graphiti-sante` OU `graphiti-preuve`, un OR), donc
`preuve.copies` devait valoir 1, pas 2 : avec copies=2 la porte des niveaux 2/3/4 exigeait `>= bool 2` copies
vertes impossibles → le module restait coincé au niveau 1-2 alors qu'il RÉPOND. Correction appliquée en live
(re-render niveaux chirurgical + reload) : #364 passe de 2 à **4 (RÉPOND)**, niveau honnête.

- docs/SLO_MODULES.json, fiche 364 : `preuve.copies` 2 → 1 (une seule occurrence, ancrée sur la promql
  installe propre à #364 ; `canari.copies` inchangé).

Le 4.5 reste tenu par le budget d'erreur de l'objectif Sloth `graphiti-travail` (négatif, ~20 % sur 1-3 j) :
fait terrain, pas un défaut de fiche ; se corrige quand Graphiti se stabilise.
