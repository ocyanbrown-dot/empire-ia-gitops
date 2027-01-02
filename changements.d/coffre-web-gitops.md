# coffre-web : droit d'écriture OpenBao débloqué + geste d'exposition documenté (enabler ARGENT)

FOCUS point 6 (tous les modules EN SERVICE) : `coffre-web` — la page « Autoriser » zéro-coller Meta/Instagram →
OpenBao (issue #1083) — est déjà réconcilié en GitOps (`nomad/jobs/coffre-web.nomad.hcl`, fidèle au live : port 8277,
tags `outillage`/`coffre`/`meta-oauth`, `python:3.12-slim`, stdlib seule, `/healthz` sain). Mais il ne pouvait **ni
lire ni écrire** le coffre : `auth/jwt-nomad/login role=coffre-web` répondait **HTTP 400** (rôle absent du vault
vivant), et le one-shot censé l'appliquer échouait silencieusement.

Cause racine (corrigée ici) : `nomad/brouillons/openbao-administration.nomad.hcl` passait `bound_claims` en argument
CLI `bound_claims='{"nomad_job_id":"coffre-web"}'`, reçu comme une **chaîne** → OpenBao 500 (« Field canonicalization
failed … expected type `map[string]interface {}`, got unconvertible type `string` »). Le brouillon n'avait donc
**jamais** appliqué le rôle. Correctif : envoyer le corps de la requête en **JSON par stdin**
(`bao write auth/jwt-nomad/role/coffre-web -`), qui type `bound_claims` comme une vraie map. Le bloc `initialize`
d'`openbao.nomad.hcl` (HCL natif `bound_claims = {…}`) était déjà correct ; seule la version CLI du one-shot était
buggée.

Preuve vivante (02/01) : one-shot corrigé joué sur la tour → `ROLE_COFFRE_WEB_APPLIQUE` ; `bao read
auth/jwt-nomad/role/coffre-web` confirme `bound_claims=map[nomad_job_id:coffre-web]`, `role_type=jwt`,
`token_policies=[depot-cles]`, `user_claim=/nomad_job_id`. La page coffre-web est passée de « coffre injoignable
(HTTP 400) » à « pas encore pose » → elle obtient un jeton `depot-cles` et accède à `secret/data/fournisseurs/*`
(create/update/read). Job admin **purgé** (aucun minteur de jeton admin résiduel). Aucun témoin écrit dans le coffre
(zéro donnée parasite) ; aucun secret affiché ni journalisé.

Exposition publique HTTPS (étape OAuth Meta) **non faite ici, à dessein** : page liée aux secrets, et le tunnel
Cloudflare `empire-mcp` (module 7, id `6051b5de-…`) est géré **à distance** (hors GitOps), donc l'Access ne peut être
garanti par un changement de dépôt — la consigne de sécurité impose alors de ne pas publier et de documenter le geste.
`docs/COFFRE_META_OAUTH.md` (étape 3, option c) donne le geste exact (lead/Ocyan) : CNAME `coffre.n4yc0.digital` →
tunnel `empire-mcp`, règle d'ingress → `http://100.64.0.2:8277`, app Access restreinte à Ocyan, puis
`nomad var put nomad/jobs/coffre-web public_url="https://coffre.n4yc0.digital"`. redirect_uri Meta :
`https://coffre.n4yc0.digital/callback`.

Pas de fiche SLO/registre ni de sonde de travail ajoutée : `coffre-web` reste classé **outillage** (décision portée
par l'en-tête du job sur `main` : « pas de fiche SLO_MODULES.json ni de sonde de travail »), et une sonde publique ne
peut exister avant l'exposition. Piste laissée au lead : sonde interne « page joignable ET coffre joignable » (corps
sans « coffre injoignable ») si l'on veut mettre l'outil sous preuve — à faire avec soin (l'édition de conf.d Gatus
est sensible).

Refs #1083
