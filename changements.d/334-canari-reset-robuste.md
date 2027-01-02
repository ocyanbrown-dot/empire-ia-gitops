## 01/01 : session modules, #334 preuve canari 5c lisible au rechargement de Gatus (FOCUS point 4)

Le module #334 (Gatus, 2e vérification « a-t-il produit quelque chose ? ») PRODUIT (il attrape en
direct des outils non-producteurs — preuve-bpftune-vps, preuve-onwatch-releve au rouge ; budget
gatus-mesure sain), mais son niveau ne tenait jamais à cause d'un reset de compteur. La charte lisait
donc un faux niveau (FOCUS point 4 : la charte comprise et appliquée, sans fausse descente).

La preuve canari 5c lisait `sum(increase(gatus_results_total{name="preuve-canari",success="false"}[2h]))`.
preuve-canari est un canari voulu-rouge (external-endpoint `heartbeat: {interval: 30m}`, rien ne le
pointe jamais → « no update received », aucune alerte). À chaque rechargement à chaud de la conf.d de
Gatus, `gatus_results_total` est remis à zéro et la série disparaît jusqu'au prochain battement →
increase() retombe à 0 → 5c illisible → le module chute 5/4.5 et le chrono de remontée 1 h repart sans
jamais finir (même classe que #992, #978).

Correctif (docs/SLO_MODULES.json, fiche #334, preuve.canari) — ne touche NI slo/gatus.yaml, NI un
seuil, NI la largeur de fenêtre (fenêtre 2 h conservée telle quelle) :
- promql : `count((last_over_time(gatus_results_endpoint_success{name="preuve-canari"}[2h]) == 0))`
- source : `count(last_over_time(gatus_results_endpoint_success{name="preuve-canari"}[2h]))`

On lit la JAUGE d'état `gatus_results_endpoint_success` (elle existe, vérifiée live) au lieu du
compteur remis à zéro. `last_over_time` lit le DERNIER échantillon scrapé, qui persiste dans le TSDB
de Prometheus malgré le reset de Gatus ; la fenêtre 2 h est ≥ la cadence 30 min du canari et couvre
les trous de 35 à 95 min observés dans le TSDB → le 5c reste lisible pendant le trou. last_over_time
(et PAS max_over_time) reflète le dernier résultat : un échec frais apparaît et n'est jamais masqué
par une réussite ancienne (jamais vrai par défaut, R3). La source est enveloppée de la même façon.
Même idiome que les autres canaris du registre (count((*_over_time(...) == N))) ; canari-ntfy
enveloppe déjà sa source dans last_over_time. Refs #418.
