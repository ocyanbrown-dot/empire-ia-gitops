## 01/01 : DisqueVaManquer ne tire plus sur une dent de scie (FOCUS point 5)

La page `DisqueVaManquer` a sonné le 01/01 vers 06:07 ET sur le `/` du VPS — **fausse alerte** : le disque n'allait
pas manquer. Vérifié en direct : `/` du VPS est une **dent de scie à tendance plate** (libre ~9,3 ↔ ~11,7 Go, amplitude
~2 Go, tendance 24 h quasi nulle — aujourd'hui *meilleur* qu'il y a 24 h), pas une fuite. Même classe que #885 (disque
C du portable qui sonnait « par marches », sans remplissage continu) et que les fausses alertes disque du VPS (#730).

**Cause racine** : la règle projetait le vide avec `predict_linear` sur **une seule** fenêtre de 6 h. Quand la fenêtre
tombait sur une descente de la dent de scie, la pente extrapolée passait sous zéro et la page tirait (après `for: 30m`).
La dent de scie elle-même vient du **masquage de secrets mcp-duet** (#254) qui stage ~2 Go dans `/tmp` (= `/`) toutes
les 15-30 min puis les rend ; sur un `/` chroniquement à ~89 %, ce transitoire affole le prédicteur.

**Correctif (durcit, n'affaiblit pas)** : `DisqueVaManquer` exige désormais que la pente projette le vide sur les
**deux** fenêtres **6 h ET 24 h** (pour les disques Linux comme pour les volumes Windows). Une vraie fuite monotone
tire toujours — la fenêtre 24 h la voit ; une oscillation à tendance plate est filtrée. Le plancher de sécurité
`DisquePresquePlein` (< 10 % libre) reste inchangé : une vraie pénurie soudaine tire encore.

- `roles/verite/templates/regles_verite.yml.j2` : alerte `DisqueVaManquer`, expression à double fenêtre (AND 6 h/24 h).
- `outils/tests_prometheus/memoire_disque.yml` : nouveau cas **dent de scie** parfaitement périodique (finit où il
  commence) qui **ne doit PAS** tirer — c'est la preuve rouge→vert (l'ancienne règle 6 h aurait tiré sur la descente
  finale ; la nouvelle non). Le cas de déclin **monotone** existant tire toujours : aucune régression.

Réversible : une expression de règle + un cas de test ; Prometheus relit seul ses règles (déjà vérifiées par promtool
en CI avant toute machine). Aucune donnée touchée.

Refs #885
