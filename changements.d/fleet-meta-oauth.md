## 01/01 18:40Z : fleet, page web coffre Meta/Instagram OAuth (FOCUS point 6)

Sert le point 6 (chapitre terminé = TOUS les modules EN SERVICE) : lève le blocage « creds » des modules de production
Instagram #229/#179, qui ne peuvent pas passer EN SERVICE sans les clés `secret/data/fournisseurs/instagram-meta/*`.

Outillage « zéro-coller » (#229/#179), équivalent web du wizard SSH `coffre_assistant.sh` (passation 31/12, point 2),
pour Ocyan au téléphone — sans copier-coller de jeton et sans qu'aucun secret ne passe par le chat ni un journal.

- `nomad/jobs/coffre-web.nomad.hcl` : service sur la tour (réseau maillage, `http://100.64.0.2:8277`), image
  `python:3.12-slim` figée (déjà sur la tour), **stdlib seule** (aucune dépendance pip). Formulaire masqué app_id/
  app_secret → `…/instagram-meta/app` ; trois boutons « Autoriser » → Facebook Login (OAuth2, `state` + PKCE S256) →
  callback échange le code contre un jeton long, lit `ig_business_id`/`page_id` (non-secrets) et écrit
  `{access_token, ig_business_id, page_id}` par persona. `app_secret`/`access_token` jamais affichés ni journalisés.
- Écriture coffre : RÉUTILISE le patron depot-cles — identité de charge Nomad (`aud=openbao`) → `auth/jwt-nomad/login`
  rôle `coffre-web`, **MÊME policy `depot-cles`** (create/update/read sur `secret/data/fournisseurs/*`). Le rôle
  `coffre-web` est ajouté au bloc `initialize` de `nomad/jobs/openbao.nomad.hcl` (on NE mute PAS `depot-cles`).
- `nomad/brouillons/openbao-administration.nomad.hcl` : one-shot MANUEL (jamais auto-soumis) qui applique le rôle
  `coffre-web` sur le vault vivant via l'identité admin déjà bootstrappée (le bloc `initialize` ne rejoue qu'au bootstrap).
- `docs/COFFRE_META_OAUTH.md` : setup exact (app Meta Business + Facebook Login + Instagram Graph ; « Valid OAuth
  Redirect URI » = `<URL_PUBLIQUE>/callback` ; rôle à appliquer ; exposition HTTPS à brancher — aucun tunnel neuf bâti).

Chemin d'écriture `secret/data/fournisseurs/instagram-meta/*` (policy `depot-cles`) prouvé vivant avec un témoin bidon
écrit puis effacé (PR). Outillage : pas de fiche `docs/SLO_MODULES.json`. Zéro-perte, réversible, aucun service vivant touché.
