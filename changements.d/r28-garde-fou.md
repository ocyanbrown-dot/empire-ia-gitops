## 20/12 23:45Z : coordination, garde-fou R-28 (FOCUS point 6)

Incident PR 648 : ansible-lint suivait site.yml dans tous les rôles (167 fichiers) malgré R-28 et F-13. site.yml se lit maintenant seul (rôles et taches exclus), taches/*.yml deviennent des cibles, et le CI devient rouge si ansible-lint lit plus de fichiers que ceux ciblés (Ocyan 20/12 6:08 PM : « je veux la cause pour ne plus que ça arrive »).
