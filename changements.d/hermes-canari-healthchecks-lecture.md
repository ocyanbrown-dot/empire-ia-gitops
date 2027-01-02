## canari-healthchecks retente sa première lecture de l'API (#402) — FOCUS point 6

`slo-healthchecks` est rouge depuis le cycle de 13:50:43Z le 02/01. Ce cycle, et ceux de 05:19:02Z et 08:28:46Z, ont
échoué en moins d'une minute (Prometheus). Le silence mesuré dure 160 s : le script s'est donc arrêté à sa première
lecture de l'API, sans tester la détection du silence. healthchecks n'a pas été remplacé à 13:50Z (même allocation).

La lecture est retentée 5 fois, 55 s au plus, comme la clé publique dans canari-route (#1112). L'erreur de curl n'est
plus jetée : elle reste dans le journal de la tâche. Un échec persistant reste un échec ; le silence de 160 s et la
vérification de l'alerte ne changent pas.

Non prouvé : pourquoi l'API n'a pas répondu. Le journal le dira au prochain échec.

Test : `tests/test_canari_healthchecks_lecture.py`. Retour : annuler ce commit.
