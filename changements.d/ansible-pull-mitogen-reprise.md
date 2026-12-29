## 29/12 : réconciliateur — réarmement de Mitogen sur la tour (FOCUS point 6)

Refs #686.

Mitogen est coupé sur le contrôleur (tour) depuis le 18/12 23:49 ET et n'a jamais été relevé : tous les
passages ansible-pull tournent en stratégie `linear`, lente (relevé etat/passages_cpu.txt : 468 à 1783 s
par passage). Conséquence mesurée EN DIRECT : le dernier commit valide est appliqué en ~18 min (tour) à
~34 min (VPS), très au-dessus de l'objectif « commit appliqué en moins de 5 min » ; les alertes
`GitopsCommitTropLent` (page) et `SloBudgetAnsiblePullPassage` (ticket) sont en feu.

La cause d'origine de la coupure (un play du portable Windows qui figeait sous Mitogen) est corrigée : tous
les plays portable/Windows sont épinglés `strategy: ansible.builtin.linear` dans site.yml et gardés par
tests/test_portable_sans_mitogen.py. On réarme donc Mitogen sur le contrôleur Linux en changeant la valeur
de `ansible_pull_tour_mitogen_reessai` (roles/ansible_pull_tour/defaults/main.yml) : une valeur nouvelle lève
la coupure (`.coupe`) et le passage suivant retourne sous `mitogen_linear`. Auto-protection conservée : si un
passage recasse (sortie ≠ 0/2/75), l'ExecStopPost de l'unité recrée `.coupe` et le passage suivant retombe en
stratégie normale.

Comportement inchangé côté code : seule une valeur de defaults/main.yml change (aucun fichier sous
roles/*/files, roles/*/templates, outils/ ou ci/), donc pas de preuve rouge/vert exigée (F-16).
