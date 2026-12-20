# Erreurs connues : Conftest (open-policy-agent/conftest)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT la mise en service, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : v0.71.0 (OPA 1.21.0) ; ci/verifs.sh (CONFTEST_VERSION) et nomad/jobs/canari-conftest.nomad.hcl
  (image openpolicyagent/conftest, étiquette@sha256)
- Lu le : 19/12 21:10 ET, par : session conftest (Claude)
- Sources lues :
  - issues : `gh search issues --repo open-policy-agent/conftest` « exit code », « docker image git », « json parser
    unicode » ; 8 issues lues (#387, #741, #1164, #544, #518, #1127, #640, #485)
  - image officielle v0.71.0 lue : Alpine, avec git, wget et sh (essai `docker run` du 19/12)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | une règle qui ne compile pas rend le même code 1 qu'un refus | Conftest sort 1 pour un échec de règle comme pour une erreur de compilation (2 seulement avec --fail-on-warn) | toutes | oui : le canari prendrait une règle cassée pour un refus | 4 | 2 | 4 | le canari et ci/verifs.sh lisent le texte du refus attendu (« écrit à la main », « « mission » vide », « sans décision d'Ocyan »), jamais le code seul | tests/test_options_off.py::test_regle_et_canari_branches | open-policy-agent/conftest #387 |
| 2 | une clé absente rend la règle indéfinie : aucun deny, donc vert | Rego : accès à une clé non définie = indéfini, pas faux | toutes | oui : une option sans « ligne » passerait | 4 | 3 | 4 | object.get partout dans policy/options ; témoin fautif refusé à chaque CI et toutes les 6 h | tests/test_options_off.py::test_conftest_refuse_le_temoin | open-policy-agent/conftest #1164 |
| 3 | le code de sortie d'un greffon n'est pas rendu | conftest ne relayait pas le code des greffons | avant v0.25 | non : aucun greffon | 1 | 1 | 2 | aucun greffon utilisé | sans objet | open-policy-agent/conftest #741 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
