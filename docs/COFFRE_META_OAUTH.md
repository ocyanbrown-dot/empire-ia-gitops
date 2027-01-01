# Coffre Meta / Instagram — page web « Autoriser » (zéro-coller)

Outillage (#229/#179). But : remplir `secret/data/fournisseurs/instagram-meta/*` dans OpenBao **sans copier-coller de
jeton** et **sans qu'aucun secret ne transite par le chat ni par un journal**. C'est l'équivalent web du wizard SSH
`~/travail/setup/coffre_assistant.sh` (passation 31/12, point 2), pour Ocyan au téléphone.

- Job : `nomad/jobs/coffre-web.nomad.hcl` (service, tour, réseau maillage, `python:3.12-slim`, stdlib seule).
- Écoute : `http://100.64.0.2:8277` sur le maillage (appareils tailnet d'Ocyan, iPhone compris).
- Coffre : `secret/data/fournisseurs/instagram-meta/{app,grace-blair,nicole-jacques,wowproductsclub}`.

## Ce que la page fait
1. **App Meta (une fois)** — formulaire masqué `app_id` + `app_secret` → écrit `…/instagram-meta/app`.
   `app_secret` est un SECRET : jamais journalisé, jamais ré-affiché.
2. **Par persona (clic)** — bouton « Autoriser » → Facebook Login (OAuth2, `state` + PKCE S256 anti-CSRF) avec les
   scopes de publication Instagram (`instagram_basic`, `instagram_content_publish`, `pages_show_list`,
   `pages_read_engagement`, `business_management`). Le callback échange le `code` contre un **jeton long** (long-lived),
   lit par la Graph API les ID **non-secrets** (`ig_business_id`, `page_id`) et écrit
   `{access_token, ig_business_id, page_id}` dans `…/instagram-meta/<persona>`. Aucun secret affiché.

Écriture OpenBao : l'app présente l'**identité de charge Nomad** (JWT, `aud=openbao`) à `auth/jwt-nomad/login`
avec le rôle `coffre-web` (MÊME policy `depot-cles` : create/update/read sur `secret/data/fournisseurs/*`). C'est le
patron du wizard SSH, réutilisé tel quel — aucune auth réinventée, aucun secret OpenBao dans l'image ni dans le job.

---

## Étapes d'activation (dans l'ordre)

### 1. Rôle OpenBao `coffre-web` (une fois, sur le vault vivant) — **lead**
Le rôle est déclaré dans `nomad/jobs/openbao.nomad.hcl` (bloc `initialize`), mais ce bloc ne rejoue qu'au **bootstrap
d'un stockage vide** : sur le vault déjà descellé, il faut l'appliquer une fois. Un one-shot prêt, qui réutilise
l'identité admin déjà bootstrappée (aucun jeton racine) :

```
export NOMAD_ADDR=http://100.64.0.2:4646
env -u NOMAD_TOKEN nomad job run nomad/brouillons/openbao-administration.nomad.hcl
env -u NOMAD_TOKEN nomad alloc logs -job openbao-administration   # attendu : ROLE_COFFRE_WEB_APPLIQUE
env -u NOMAD_TOKEN nomad job stop -purge openbao-administration    # ranger
```
Tant que le rôle n'existe pas, la page **sert quand même** ; seule l'écriture échoue proprement (rien perdu).
Réversible : `bao delete auth/jwt-nomad/role/coffre-web`.

### 2. App Meta (côté Meta) — **Ocyan** (geste personnel [D-37] : sa connexion Meta)
Dans <https://developers.facebook.com/> :
- Créer une app de type **Business**.
- Ajouter les produits **Facebook Login for Business** (ou Facebook Login) **et Instagram Graph API**.
- Facebook Login → Paramètres → **« Valid OAuth Redirect URIs »** = l'URL de callback EXACTE de la page
  (voir étape 3) : `<URL_PUBLIQUE>/callback`. Elle doit correspondre au caractère près.
- Relever l'**App ID** et l'**App Secret** : à entrer dans le formulaire de la page (étape 1 « App Meta »), jamais ici.
- Chaque persona (grace-blair, nicole-jacques, wowproductsclub) est un compte **Instagram Business** rattaché à une
  **Page Facebook** ; au clic « Autoriser », se connecter avec le compte qui administre la Page du persona visé.

Note : Meta ne contacte jamais la page lui-même — c'est le **navigateur d'Ocyan** qui est redirigé vers
`<URL_PUBLIQUE>/callback`. L'échange `code`→jeton, lui, est un appel **sortant** de la tour vers `graph.facebook.com`.

### 3. Exposition HTTPS de la page — **lead/Ocyan** (non bâtie ici : aucun tunnel neuf)
Meta exige un `redirect_uri` en **HTTPS** que le navigateur d'Ocyan atteint. Aucune exposition publique HTTPS n'est
trivialement réutilisable dans le dépôt (le maillage est Headscale privé ; `maillage_serve` ne fait que du TCP brut
sans certificat ; Caddy du VPS ne sert que Headscale en `hs.n4yc0.digital`). Le playbook interdit de bâtir un tunnel
neuf en aveugle, donc la page n'écoute que sur le maillage et l'exposition reste à brancher. Options, de la plus
simple à la plus lourde :

- **(a) `tailscale serve` HTTPS sur la tour** — si Headscale émet des certificats de nœud (MagicDNS + TLS activés) :
  `tailscale serve --bg --https=443 http://100.64.0.2:8277` donne `https://<tour>.<domaine-magicdns>/`.
  `redirect_uri` = `https://<tour>.<domaine-magicdns>/callback`. À vérifier : la version de Headscale 0.29.8 émet-elle
  des certs de nœud. C'est la piste « zéro tunnel neuf » préférée si elle marche.
- **(b) vhost Caddy public sur le VPS** — ajouter un sous-domaine (DNS « nuage gris », cf. README) qui reverse-proxie
  vers `http://100.64.0.2:8277` par le maillage. `redirect_uri` = `https://<sous-domaine>/callback`. Réutilise le Caddy
  existant mais demande un enregistrement DNS + une route.
- **(c) Cloudflare Access / tunnel** — recommandé pour la sécurité (identité = Ocyan devant la page), mais aucun
  tunnel Cloudflare n'est aujourd'hui en service : à créer si c'est la voie choisie.

Une fois l'URL choisie, la déposer dans la variable Nomad (hors dépôt, jamais commitée) :
```
env -u NOMAD_TOKEN nomad var put nomad/jobs/coffre-web public_url="https://…"
```
`change_mode=restart` relance la tâche ; les boutons « Autoriser » s'activent. `redirect_uri` = `public_url` + `/callback`.

---

## Sécurité
- **Ce n'est PAS un endpoint ouvert d'écriture au coffre.** La page n'écoute que sur le maillage privé (appareils
  tailnet d'Ocyan). Pour un accès public, la mettre **derrière Cloudflare Access (identité = Ocyan)** — recommandé.
- **Anti-CSRF** : `state` (imprévisible, à usage unique, TTL 10 min) + **PKCE S256** sur l'OAuth ; jeton CSRF à usage
  unique sur le formulaire de setup. En-têtes `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`.
- **Zéro fuite** : `app_secret` et `access_token` ne sont jamais affichés ni journalisés ; le journal ne porte que des
  **noms de champs** et des **longueurs**. Les valeurs vont du navigateur (HTTPS) → la tour → OpenBao.

## Vérifier sans rien afficher
Ce qui est posé (NOMS seulement) se lit par la page d'accueil, ou par le wizard SSH. Le chemin d'écriture
`secret/data/fournisseurs/instagram-meta/*` (policy `depot-cles`) est prouvé vivant : voir la PR (témoin bidon écrit
puis effacé). Aucun module ne lit encore ces clés, donc aucune urgence.
