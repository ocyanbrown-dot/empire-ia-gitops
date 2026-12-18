## 18/12 21:40Z : plan, plan de mise en service de tous les modules (FOCUS point 6)

Ocyan 18/12 20:40Z : « Je veux un plan concret MAINTENANT qui calcul et considère tous les facteurs vers l'objectif qui
est la mise en service de tous les modules. » Puis 20:46Z : zéro maison, « Je veux 0 ».

- `docs/PLAN_MISE_EN_SERVICE.md` : état réel par niveau (vrai_compte 15:25 ET), 627 morceaux de mesure manquants comptés
  dans les fiches, ordre calculé sur les dépendances (boucles, modules en aval), étapes 1 à 5 avec les fondateurs en
  tête ([F-19]), 4 compteurs maison avec l'objectif 0 et le module officiel de chaque pièce, débits mesurés, goulots,
  leviers et 12 décisions pour Ocyan. Relu par un agent neuf, ses remarques prises en compte (section 11).
- FOCUS [F-20] cite le plan, donc Hermes le charge avec FOCUS dans SOUL.md.
- Test statique `plan_mise_en_service` (ci/regles/regles.py), ses deux échantillons fautifs, la ligne F-20 de
  docs/REGLES_TESTS.md.

Test rouge d'abord : `tests/test_regle_plan_mise_en_service.py` (échoue sur main : ni le test, ni la règle, ni le plan).

## 18/12 21:50Z : plan v2, pannes connues avant chaque installation, décision 1 (FOCUS point 6)

- Ocyan 21:21Z : tout passe sur Claude, bascule facile vers GLM. Le plan ne bloque plus 59 modules sur la semaine Ghost
  une fois la voie Claude prouvée ; elle passe en tête de l'étape 2a.
- Ocyan 21:21Z, son idée : lire d'avance les pannes connues d'un module. Base d'erreurs connues (ITIL 4), pré-mortem,
  AMDEC : section 5.1 du plan, [R-15] dans RAPPELS.md, modèle docs/erreurs_connues/MODELE.md, liste
  ci/regles/roles_avant_r15.txt et test statique `erreurs_connues` (un nouveau rôle sans son fichier est refusé).
- Ocyan 21:24Z, décision 1 : « OUI JE DIS OUI » ; le suivant commence pendant la preuve du précédent ([F-17] et plan).
- Quota Claude : le squelette retire les appels des machines ; le travail de la session qui installe reste à mesurer.

Test rouge d'abord : `tests/test_regle_erreurs_connues.py` (échoue sur main : ni le test, ni le modèle, ni le rappel).

## 18/12 : plan v3, rien de maison pendant la construction ([F-22]) et carte des fonctionnalités ([R-17])
- FOCUS point 5 : décision 2 d'Ocyan écrite ([F-22]) ; définition du maison et remplaçant des 4 extensions dans le
  plan (sections 6 et 6.5) ; décision 3 refaite avec la garde de sortie dans la porte LLM.
- FOCUS point 6 : carte des fonctionnalités ([R-17], section 5.3), modèle et 5 premières cartes (Prefect, Prometheus,
  Backstage, Hermes Agent, MediaPipe) ; tests rien_de_maison et carte_fonctionnalites.

## 18/12 : plan v4, décision 3 tranchée ([F-23])
- FOCUS point 2 : porte LLM unique, agentgateway devant, LiteLLM derrière, 5 passerelles écartées (Ocyan 22:02Z) ;
  remplaçants des 4 extensions acceptés ; test porte_llm_unique.
