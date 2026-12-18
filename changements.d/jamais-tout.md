# Intégration : plus jamais de relecture de tous les modules (RAPPELS [R-06], FOCUS [F-13])

- Passage complet supprimé partout : le filet de 6 h du VPS et la tour passent en rapide, site.yml prend rapide par
  défaut, roles_a_jouer.py ne rend plus jamais TOUT (un en-tête touché ne rejoue rien).
- Sans passage noté, le départ est le commit de référence gitops_reference_depart.
- ci/verifs.sh (jamais_tout) refuse toute unité qui lance site.yml sans le passage rapide ni étiquettes.
