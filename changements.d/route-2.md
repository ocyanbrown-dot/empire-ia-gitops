### Route naturelle, pièce 2 : OpenBao en job Nomad, identité de charge au lieu de clés (issue #643)

- FOCUS point 5 (zéro maison : le module officiel OpenBao, décidé au lot 6, garde les secrets ; fiche 277).
- Ocyan 20/12 00:42Z : « il faut pas que ça rentre dans des murs » ; les clés des fournisseurs vivent seulement dans
  OpenBao et la passerelle, aucun programme ne les reçoit.
- Job `openbao` (openbao/openbao:2.7.4 figée par empreinte, raft sur le volume `openbao-donnees` de la tour, réseau de
  l'hôte) : scellement statique (clé tirée une fois par le play « Jobs Nomad », variable Nomad `nomad/jobs/openbao`,
  cas=0), auto-initialisation HCL (KV v2, méthode `jwt-nomad` sur la clé publique de Nomad, politiques, rôles
  nomad-taches, passerelle, depot-cles, administration), audit déclaratif, mesures Prometheus.
- Canari `canari-openbao` (OpenBao Agent, auto-auth JWT avec l'identité de charge du job, gabarit) ; bloc `vault`
  natif ajouté au rôle nomad ; son essai `canari-openbao-nomad` suit dans une PR de suite (plan refusé avant).
- Fiche 277 : preuve Nomad + Sloth `slo/openbao.yaml` ; pannes connues : docs/erreurs_connues/openbao.md (13 lignes,
  issues openbao#4202, #4431, #4484, #4690, GH-2908 ; hashicorp/nomad#28774, #28843).
- Test : tests/test_openbao.py (8 tests rouges sur main, verts sur la branche).
