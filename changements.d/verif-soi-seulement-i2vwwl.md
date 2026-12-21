## 21/12 20:50Z : intégration de R-28, plus aucune relecture complète automatique (FOCUS point 6)

Ocyan 21/12 : « je veux plus de relecture complète de rien » ; « la relecture complète à la fin d'un chapitre, c'est normal. Mais c'est la seule longue et complète qui devrait y avoir ». Issue #697.

- Cause des 7 à 12 min qui restaient à chaque module : une fiche changée dans docs/SLO_MODULES.json rendait les règles des 589 fiches et rejouait tout le test des niveaux dessus (promtool : 439 s médiane, 755 s au plus). La PR 692 visait les 51 SLO de Sloth, qui prennent environ 1 s. Maintenant : seulement les fiches changées, et le test des niveaux seulement si le calcul, ce test ou une fiche qu'il cite change, sur ces fiches-là.
- Vérificateur, politique, ansible-lint, collections ou ansible.cfg changés : petits échantillons fixes (ci/verifs.sh echantillons, `conftest verify`, ci/echantillons), un bon qui passe et un fautif refusé ; un seul lot Molecule témoin ; un seul objectif Sloth témoin ; deux rôles témoins pour les liens.
- Base de comparaison illisible ou liste des fichiers changés absente : rouge avec sa cause, plus de repli silencieux sur « complet ».
- Options OFF, documents, group_vars et « Comportement inchangé » : seulement ce que les fichiers changés touchent.
- Vu seulement en direct par les sondes ou en fin de chapitre : une politique durcie que d'anciens fichiers ne respectent pas, une version de Sloth, d'ansible-lint ou d'une collection qui casse un module non touché, un lien mort dans un rôle non touché, deux lots Molecule qui se gênent.
- Aucune limite de temps ajoutée ni changée.

## 21/12 21:00Z : intégration de R-28, fiches de Conftest et de Molecule à jour (FOCUS point 6)

Les fiches 158 et 344 et le tableau des règles disent comment ces deux modules se vérifient depuis la PR 698. Première PR qui change des fiches après elle : sa durée sur GitHub est la mesure « après » de l'issue #697.
