## 01/01 : #349 Amazon Associates — liens d'affiliation taggés (ARGENT) (FOCUS point 6)

Sert le point 6 (chapitre terminé = TOUS les modules EN SERVICE) : fait passer le module ARGENT #349 (DÉCIDÉ 16/12, lot
9b5) d'une preuve « sonde à poser » (plafonnée 4.0, sonde `ventes-affiliation` jamais bâtie) à un **vrai objectif Sloth**
sur une fonction ARGENT mesurée — sans affaiblir le SLI (on le renforce).

Fonction prouvée : **générer un lien d'affiliation taggé valide** = l'étape qui attribue la commission. C'est prouvable
avec le seul `tracking_id` (pas besoin des identifiants de connexion), donc le module peut monter honnêtement EN SERVICE
dès qu'Ocyan dépose le `tracking_id`.

- `nomad/jobs/amazon-associates.nomad.hcl` : batch périodique (chaque heure, hors VPS, `python:3.12-slim` figée, stdlib
  seule). Lit `tracking_id` dans OpenBao **au runtime** (identité de charge Nomad `aud=openbao` → `auth/jwt-nomad/login`
  rôle `amazon-associates`, policy `amazon-associates-lecture` : `read secret/data/fournisseurs/amazon-associates` —
  moindre privilège ; patron coffre-web/depot-cles réutilisé tel quel), fabrique un lien **direct et taggé** pour un ASIN
  canari, puis le **vérifie** (https, domaine Amazon, `tag == tracking_id`, **jamais un raccourcisseur** — Amazon ne paie
  pas après une redirection, registre #349). Aucune valeur journalisée (noms + longueurs).
- `slo/amazon-associates.yaml` : objectif Sloth (99 %) sur la part des exécutions réussies, lu par le **vérificateur
  indépendant** (Prometheus de la tour sur `nomad_nomad_job_summary_complete`/`_failed{parent_id="amazon-associates"}`,
  jamais le job lui-même). Fenêtres 1 h/6 h > la cadence horaire.
- `docs/SLO_MODULES.json` (fiche 349) : `preuve.travail` passe de `a_poser` à `sloth [[amazon-associates,
  lien-affiliation-tagge]]` ; `installe`/`demarre`/`repond` repointés sur les résumés de jobs Nomad ; `sli_requete`,
  `mission`, `objectif`, `fenetre`, `verificateur`, `question_live` décrivent la fonction mesurée ; la lecture des ventes
  (Playwright) reste le but du module et devient l'extension gated.
- `roles/verite/defaults/main.yml` : `amazon-associates` ajouté à `verite_slo` (sonde Gatus `slo-amazon-associates`
  auto-générée ; fausse descente transitoire ~1 h le temps que la 1re donnée coule, attendu).
- `nomad/jobs/openbao.nomad.hcl` : policy `amazon-associates-lecture` + rôle `amazon-associates` (lié au job_id
  amazon-associates) ajoutés au bloc `initialize` (DR) ; on NE mute aucune policy/rôle existants. La fusion redéploie
  OpenBao (reseal/unseal statique, ~secondes, zéro-perte), comme la PR coffre-web.
- `nomad/brouillons/openbao-administration-amazon-associates.nomad.hcl` : one-shot MANUEL (jamais auto-soumis) qui
  applique policy + rôle sur le vault vivant (identité admin déjà bootstrappée ; le bloc `initialize` ne rejoue qu'au
  bootstrap).
- `docs/AMAZON_ASSOCIATES.md`, `docs/erreurs_connues/amazon-associates.md` ([R-15]), `tests/test_amazon_associates.py`
  (F-16 : `--selftest` de la logique de taggage + refus des raccourcisseurs + câblage SLO).

Extensions gated documentées (non bâties ici, aucun affaiblissement) : lecture quotidienne du rapport Associates Central
par Playwright (exige la connexion une fois d'Ocyan + `assoc_email`/`assoc_password`, IP stable VPS) ; Product
Advertising API (approbation Amazon après ventes). Zéro-perte, réversible, aucun service vivant cassé.

Gestes restants (formulés) : (1) **lead** — lancer le one-shot d'administration OpenBao une fois après fusion ; (2)
**Ocyan** — déposer `tracking_id` au coffre (`coffre_assistant.sh`/coffre-web), jamais par le chat. Les deux faits → le
module monte seul EN SERVICE en ~1 h.
