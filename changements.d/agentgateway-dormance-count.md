# Passerelle agentgateway sous Nomad : dormance par count = 0 (correctif de signal)

FOCUS point 5 (zéro maison, une seule réalité) : le job `nomad/jobs/agentgateway.nomad.hcl` (fusionné en #1044)
restait dormant par une contrainte sur un meta absent (`meta.agentgateway_nomad = "oui"`). Or un meta n'est pas dans
la classe calculée du nœud : Nomad garde donc une **évaluation bloquée permanente** (à surveiller si un nœud posait
le meta), ce qui laisse une allocation `queued` en continu. Le SLO `nomad-placement` (slo/nomad.yaml) compte cette
`queued` 24 h/24 comme un travail coincé — un faux signal, alors que la dormance est voulue.

Ce correctif rend le job dormant par **`count = 0`** : aucune allocation désirée, donc aucune `queued`, aucune
évaluation bloquée, zéro contribution au SLO nomad-placement. La contrainte `node.unique.name = vps` (attribut, dans
la classe calculée) est conservée : au réveil (`count = 1` par un commit revu, le dépôt = la vérité), le job se place
droit sur le VPS, sans éval bloquée. Le retour revient à `count = 0`. La porte vivante (service systemd) reste
intacte : ce correctif ne touche ni la config, ni les ports, ni la base de budgets.

Preuve rouge→vert : `tests/test_agentgateway_nomad.py::test_dormant_par_count_zero` (rouge sur main = `count = 1` +
contrainte meta présentes ; vert sur la tête = `count = 0`, aucune contrainte meta).
