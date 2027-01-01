## 2027-01-01 : Rééquilibreur — candidat_present=0 réparé À LA RACINE (il balaie enfin tout le cluster) (FOCUS point 3)

Le Rééquilibreur (#972/#973, `roles/verite/files/reequilibreur.py`) tournait en ACTIF mais `empire_reequilibreur_candidat_present`
restait à 0 : il ne déplaçait JAMAIS rien, malgré un écart de réservation ~80 % (bien au-dessus de son seuil de 25 %).
La note du 30/12 expliquait ce 0 par « tout ce qui est sur la tour est épinglé » — mais c'était confondre « le nœud le
PLUS chargé n'a rien de déplaçable » avec « le cluster n'a rien de déplaçable ». Diagnostic live (API Nomad) :

- Le nœud le plus chargé était un portable saturé de jobs `system` (node-exporter, cadvisor, ollama-embed…), non
  déplaçables par nature. `choisir_deplacement` ne regardait QUE ce seul nœud et ABANDONNAIT — sans jamais examiner
  les autres nœuds surchargés (portable3, portable_linux) qui, eux, portent de vrais services déplaçables.
- Le nœud « le moins chargé » (`portable`) ne sait faire que `raw_exec` (ni docker ni bridge CNI) : le module le
  visait comme accueil pour des jobs docker, une cible INFAISABLE → sa prédiction mentait.
- Les gros services de la tour (stackstorm, langfuse, graphiti, honcho…) sont épinglés `node.unique.name=tour` pour
  une VRAIE raison écrite dans leurs specs (données sur `/mnt/hdd`, volumes Docker nommés, Docker seulement sur
  tour/vps/portable_linux) : correctement exclus — les bouger perdrait des données (hors périmètre, = déclouage manuel).

Fix racine dans la couche de décision pure (testable hors ligne) :
- **Balayage multi-nœuds** : `choisir_deplacement` parcourt les sources du plus au moins chargé et agit sur la première
  qui offre un candidat, au lieu d'abandonner au tout premier nœud.
- **Faisabilité de l'accueil** (`noeud_faisable`) : ne vise qu'un nœud capable d'exécuter l'alloc (driver présent,
  bridge CNI si le job en a besoin) ; prudence permissive si une capacité est inconnue.
- **Détection de pin affinée** (`est_pin_dur`) : seul `node.unique.name`/`unique.id` avec `=`/`==` est un épinglage
  mono-nœud ; `!=`, regexp, set_contains, distinct_hosts… ne disqualifient plus à tort une anti-affinité déplaçable.
- **Cécité aux binds Docker corrigée** (`etat_local`) : un bind à chemin hôte absolu (`/mnt/hdd/...`, clé Config
  `mount`) ou un volume Docker nommé compte désormais comme état local → jamais déplacé (durcit le zéro-perte).
- **Diagnostic « scotchés »** (`empire_reequilibreur_scotches`, lecture seule) : compte/nomme les services DOCKER
  épinglés dur à un nœud chaud (liste À VÉRIFIER pour déclouage manuel). Les jobs `raw_exec`/`exec` en sont exclus :
  leur accès au FS hôte est invisible de l'API, on ne peut rien affirmer sur leur état.

Preuve live (mode OBSERVE, aucun déplacement réel) : `candidat_present` passe de 0 à 1 — candidat réel
`prometheus-prefect-exporter` (100 MHz) de `empire-ia-portable3` (77 %) vers `empire-ia-portable4` (43 %, nœud docker
faisable), et `empire_reequilibreur_scotches=6`. Aucun garde-fou affaibli (TABOU, volume, sticky, déploiement, comptes,
santé, âge, refroidissement inchangés et testés). `tests/test_reequilibreur.py` étendu à 43 tests (tous verts).

Refs #972
