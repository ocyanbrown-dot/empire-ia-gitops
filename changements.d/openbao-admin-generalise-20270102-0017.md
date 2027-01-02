## 02/01 : openbao-administration généralisé — un bouton câble tous les rôles coffre du vault vivant (FOCUS point 6)

Refs #1083 (coffre-web, registre #229/#179) ; débloque aussi #176 (shopify-mcp) et les prochains consommateurs
ARGENT (instagram/postiz/amazon). Directive DRY d'Ocyan : le MÊME chemin fait 2× → on l'automatise.

Le brouillon `nomad/brouillons/openbao-administration.nomad.hcl` était codé en dur pour le seul rôle `coffre-web`
(un unique `bao write auth/jwt-nomad/role/coffre-web`). Or chaque consommateur ARGENT a le même besoin : appliquer
sur le vault **vivant** les policies + rôles jwt-nomad déclarés dans le bloc `initialize` d'`openbao.nomad.hcl`, qui
ne rejoue qu'au bootstrap d'un stockage vide. Généralisé : le one-shot applique maintenant, en **un seul lancement**
et idempotemment (`operation update`), **toutes** les `sys/policies/acl/*` (5) et tous les `auth/jwt-nomad/role/*`
(6) du bloc initialize.

- **Source unique, zéro duplication** : les requêtes ne sont pas recopiées dans le HCL. Elles vivent dans
  `nomad/brouillons/openbao-roles.json`, projection mécanique du bloc initialize, **regénérée** par
  `ci/regenere_openbao_roles.py` (parseur HCL pur Python, zéro dépendance). Le job lit ce JSON **au submit** via
  HCL2 (`jsondecode` + `file` + `for` + `join`) et le transforme en lignes `<path>\t<corps-json-compact>` que le
  `sh` du conteneur openbao (ni jq ni python) boucle nativement. `openbao.nomad.hcl` n'est **pas** touché (aucun
  redéploiement ni rescellage) : changement brouillon pur.
- **Garde-fou anti-dérive** : `tests/test_openbao_admin_roles.py` refuse que le JSON diverge du bloc initialize
  (mêmes paths, mêmes corps) — rouge le jour où l'on ajoute un rôle (instagram, postiz, amazon) à `openbao.nomad.hcl`
  sans regénérer le JSON. En portée : policies ACL + rôles jwt-nomad seulement. Exclus à dessein : montages de
  moteurs (`sys/mounts/*`, `sys/auth/*`, non idempotents), config jwt-nomad, secret canari (donnée).
- **Gotchas préservés** : `bound_claims` (map) envoyé en JSON par **stdin** (`bao write <path> -`), jamais en
  argument CLI (sinon OpenBao 500) ; auth par **identité de charge** Nomad, rôle `administration` (aucun jeton
  racine, aucun secret dans le job) ; `constraint node.unique.name == tour` ; `type=batch`, `restart`/`reschedule`
  à 0 ; reste un **brouillon** (jamais dans `nomad/jobs/`, jamais auto-soumis par ansible-pull). Journal :
  `APPLIQUE:<path>` par requête, `ADMINISTRATION_TERMINEE` à la fin (non-zéro si une écriture échoue).
- **Doc** : `docs/erreurs_connues/shopify_mcp.md` (panne 7) et `docs/COFFRE_META_OAUTH.md` (étape 1) disent qu'un
  seul lancement applique tous les rôles en attente ; `nomad/brouillons/LISEZMOI.md` mis à jour.

Réversible : ACL seulement, aucune donnée, aucun secret ; `bao delete auth/jwt-nomad/role/<x>` (ou
`sys/policies/acl/<x>`) reverse un ajout. Validé : `nomad job validate` OK, rendu HCL2 → 11 lignes, boucle `sh`
→ 11 `APPLIQUE:` + `ADMINISTRATION_TERMINEE`.
