## healthchecks a 5 min pour démarrer avant que Nomad le relance (#402) — FOCUS point 6

`slo-healthchecks` est resté rouge le 02/01 après #1149. Les cycles du canari de 14:34Z et 15:27Z ont échoué pendant que
le veilleur redémarrait : conteneurs partis à 14:30:31Z, 14:33:25Z, 15:24:13Z et 15:27:29Z (Prometheus, cAdvisor). Aucun
manque de mémoire n'a été compté par le noyau.

Celui de 15:24:13Z n'avait pas fini de démarrer 135 s plus tard, puis il a été remplacé. `grace` passe de 90 s à 5 min,
comme pour graphiti-mcp (#1151).

Effet secondaire : après un démarrage, un veilleur bloqué est relancé plus tard (environ 6 min au lieu de 3).

Non prouvé : les événements Nomad n'ont pas été lus, donc `check_restart` est déduit des durées. La cause du premier
redémarrage de chaque série reste à trouver ; ce changement évite seulement qu'un démarrage lent soit coupé.

Test : `tests/test_healthchecks_demarrage_lent.py`. Retour : annuler ce commit.
