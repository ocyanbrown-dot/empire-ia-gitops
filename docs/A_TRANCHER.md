# À trancher par Ocyan : 18 questions, rien d'autre

Tout ce qui n'est pas ici est déjà tranché : docs/DECISIONS.md. Aucune de ces questions ne bloque un travail en cours : une
session ne les lui pose pas une par une, elle avance sur le reste ([R-32]).

Des 72 propositions du 15/12, 63 ont leur réponse et 9 attendent encore (les 9 premières). Les 9 autres viennent du registre
et du glossaire. Une réponse d'Ocyan sort la ligne d'ici et entre dans DECISIONS.md, le jour même.

## Reste des 72 propositions du 15/12 (9)
1. (registre 33) **Keep**, qui regroupe les alertes d'une même panne : l'écarter ? Alertmanager les regroupe déjà.
2. (registre 46) **aide** : le retirer une fois Falco et osquery prouvés ? Ils surveillent les mêmes fichiers.
3. (registre 65, 253, 254, 255, 256, 257) **OpenHands** : le remplacer par ruff, ansible-lint et shellcheck d'abord (aucun appel de modèle), puis Aider, puis mini-swe-agent en secours ? Il veut « le module officiel le plus qualifié » avec le moins d'appels.
4. (registre 82) **exo**, un LLM réparti sur plusieurs appareils : à garder ou à écarter ? L'ancienne raison de l'écarter (« pas de llm sur le processeur de la tour ») est tombée le 21/12 ([D-22]).
5. (registre 156) **Build Your Own Radar** : l'écarter ? Le Tech Radar de Backstage fait le même dessin.
6. (registre 174) **Voyager** : l'écarter ? Code de recherche arrêté depuis 2024.
7. (registre 182) **ProactiveAgent** : l'écarter ? Code de recherche, rien d'utilisable tel quel.
8. (registre 194) **Registre MCP officiel** : l'enlever de la liste ? Il se consulte en ligne et ne s'installe pas.
9. (registre 196) **LatentMAS** : l'écarter ? Il demande des modèles sur une carte graphique à nous.

## Propositions faites depuis (9)
10. (registre 49) **WhatsApp de Hermes** : passer à l'API officielle de Meta ? Elle demande un compte à lui.
11. (registre 266) **Règle Semgrep** qui refuse un appel de modèle sans clé d'appelant : oui ou non ?
12. (registre 274) **REA Growth**, analyse de croissance des concurrents : oui ou non ?
13. (registre 282) **rote**, qui change une compétence répétée en code : oui ou non ?
14. (registre 287) **OpenEvolve**, en plus de GEPA déjà décidé : oui ou non ?
15. (registre 292) **Kingfisher**, en secours de TruffleHog : oui ou non ?
16. (registre 294, 296, 297) **Datasette** (lire les bases SQLite), **MeshCentral** et **UpSnap** (reprendre et réveiller un appareil à distance) : oui ou non ?
17. (registre 298, 299) **tenacity et pybreaker**, reprises et disjoncteur en Python : oui ou non ?
18. **Vale** (vale-cli/vale), qui vérifie les définitions du glossaire dans la CI : oui ou non ?

## Ce qui n'est pas une question
- Les 140 modules « non décidé » de docs/SLO_MODULES.json absents du registre : des candidats comparés. Une session en prend
  un seulement s'il est le meilleur de sa catégorie ([R-25]).
- Ses gestes à lui (connexions, comptes, sudo, achats) : docs/PLAN_MISE_EN_SERVICE.md, section 9, point 6.
