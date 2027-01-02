# Amazon Associates (#349) — liens d'affiliation taggés → commissions

Module ARGENT (registre #349, DÉCIDÉ 16/12 21:59 « je dis oui! », lot 9b5). But : que chaque vente Amazon issue de nos
contenus (Grace, Nicole…) soit **attribuée** à sa source, donc payée en commission. L'attribution passe par un
**identifiant de suivi** (`tracking_id`) placé en paramètre `tag=` sur un lien **direct** vers le produit — **aucun
raccourcisseur** devant le lien (Amazon ne paie pas la commission après une redirection, registre #349).

## Ce que le module prouve maintenant (fonction ARGENT honnêtement atteignable)
Le job Nomad `nomad/jobs/amazon-associates.nomad.hcl` (batch périodique, chaque heure) :
1. lit le `tracking_id` dans OpenBao **au runtime** (`secret/data/fournisseurs/amazon-associates`), jamais en dur ;
2. fabrique un lien d'affiliation **direct et taggé** pour un ASIN canari ;
3. **vérifie** le lien : `https`, domaine Amazon (`amazon.<tld>`), `tag == tracking_id`, aucun raccourcisseur.

C'est la preuve que l'attribution de commission est opérationnelle — prouvable avec le seul `tracking_id` (pas besoin des
identifiants de connexion). Mesure par le **vérificateur indépendant** (Prometheus de la tour lit
`nomad_nomad_job_summary_complete`/`_failed{parent_id="amazon-associates"}`, jamais le job lui-même).
SLO : `slo/amazon-associates.yaml` (objectif 99 %). Fiche charte : `docs/SLO_MODULES.json`, module 349.

## Auth coffre (patron depot-cles / coffre-web réutilisé tel quel)
Identité de charge Nomad (JWT, `aud=openbao`) → `auth/jwt-nomad/login` rôle **amazon-associates**, policy
**amazon-associates-lecture** (moindre privilège : `read` sur le seul chemin `secret/data/fournisseurs/amazon-associates`).
Déclarés dans le bloc `initialize` de `nomad/jobs/openbao.nomad.hcl`. Aucun secret OpenBao dans l'image ni le job ;
aucune valeur n'est journalisée (noms de champs et longueurs seulement).

## Étapes d'activation (dans l'ordre)

### 1. Policy + rôle OpenBao (une fois, sur le vault vivant) — **lead**
Le bloc `initialize` d'OpenBao ne rejoue qu'au bootstrap d'un stockage vide ; sur le vault déjà descellé, appliquer une
fois. Un one-shot prêt, qui réutilise l'identité admin déjà bootstrappée (aucun jeton racine) :

```
export NOMAD_ADDR=http://100.64.0.2:4646
env -u NOMAD_TOKEN nomad job run nomad/brouillons/openbao-administration-amazon-associates.nomad.hcl
env -u NOMAD_TOKEN nomad alloc logs -job openbao-administration   # attendu : ROLE_AMAZON_ASSOCIATES_APPLIQUE
env -u NOMAD_TOKEN nomad job stop -purge openbao-administration    # ranger
```
Tant que le rôle n'existe pas, le job **échoue proprement** (rouge honnête, rien perdu) et le module reste sous EN
SERVICE. Réversible : `bao delete auth/jwt-nomad/role/amazon-associates` ; `bao policy delete amazon-associates-lecture`.

### 2. Déposer le `tracking_id` au coffre — **Ocyan** (sans copier-coller par le chat)
Par le wizard SSH `~/travail/setup/coffre_assistant.sh` ou la page coffre-web, écrire dans
`secret/data/fournisseurs/amazon-associates` :
- `tracking_id` — l'identifiant de suivi du compte/emplacement (ex. `moncompte-20`). **Requis** pour le lien taggé.
- `marketplace` (optionnel) — domaine du marché, défaut `www.amazon.com` (`www.amazon.ca`, `www.amazon.co.uk`…).
- `assoc_email`, `assoc_password` — **requis seulement pour l'extension « lecture des ventes »** (voir plus bas).

Le `tracking_id` apparaît publiquement dans chaque lien publié (ce n'est pas un secret fort) ; les identifiants de
connexion, eux, sont sensibles et ne servent qu'à l'extension Playwright. Un `tracking_id` par compte et par emplacement
(registre #349) : ajouter d'autres chemins `fournisseurs/amazon-associates-<compte>` au besoin et étendre `AA_BASE`.

### 3. Montée automatique
Dès que le rôle est appliqué **et** le `tracking_id` déposé, le canari horaire passe au vert ; le module monte seul à
PROBATION EN SERVICE (4.5) puis EN SERVICE (5) en ~1 h (charte v2), sans autre geste.

## Extensions GATED (non bâties ici)
- **Lecture quotidienne des ventes (Playwright, `microsoft/playwright-python`)** — Amazon ne donne pas d'API de ventes
  aux petits comptes : télécharger chaque jour le rapport d'Associates Central et rattacher chaque vente à son
  `tracking_id`. Exige la **connexion une fois d'Ocyan** (geste personnel [D-37]) + `assoc_email`/`assoc_password` au
  coffre, un navigateur headless et, souvent, une IP stable (d'où le provider **VPS** au registre). À bâtir en tâche
  séparée (sur le VPS, ligne `# vps : lecture ventes Associates`), prouvée par un second objectif Sloth sur la fraîcheur
  du relevé. Non inclus dans cette tranche : aucun affaiblissement du SLI actuel.
- **Product Advertising API (PA-API 5.0)** — données produit officielles, mais Amazon n'accorde l'accès qu'après des
  ventes qualifiantes (≈ 3 en 180 j). Gated sur l'approbation + `access_key`/`secret_key`/`partner_tag` au coffre.

## Honnêteté / réversibilité
- Aucun raccourcisseur n'est jamais généré (l'attribution se perd après une redirection).
- Le lien complet (qui porte le `tracking_id`) n'est pas journalisé ; seule la preuve de forme l'est.
- Zéro-perte : le job ne touche rien ; OpenBao garde ses données (volume host, descellement statique).
- Retrait : retirer le job, le SLO, l'entrée `verite_slo` et remettre la fiche 349 au besoin ; supprimer rôle+policy.
