## Vérité : la relecture Prometheus du réconciliateur ne coupe plus à 30 s — FOCUS point 6

Le passage ansible-pull de la tour échouait à CHAQUE cycle sur une seule tâche : la relecture de Prometheus
(`/-/reload`, rôle `verite`). La relecture est synchrone et, avec 285 groupes / 3786 règles (fiches niveaux +
SLO Sloth, une paire par module), prend ~56 s sur la tour (mesuré le 29/12 à 00:00 ET, charge 7). Le délai par
défaut de `ansible.builtin.uri` (30 s) la coupait donc TOUJOURS (`status -1`, « Connection failure: timed out »),
seule tâche en échec qui faisait rater le play de la tour (tour `ok=91 failed=1`, vps `failed=0`) : depuis la
réactivation du mode appliquer (28/12), l'apply ne convergeait jamais, chaque cycle réécrivant `.echec`.

Correctif chirurgical : `timeout: 240` sur cette seule tâche. La relecture, déjà validée par `promtool check`
juste avant, a le temps de finir ; au-delà de 4 min c'est un vrai problème et la tâche doit encore échouer — donc
pas de `failed_when: false` ici (volontairement, à la différence des relectures Alertmanager/blackbox). Aucune
autre tâche, aucune autre règle touchée.

Refs #686
