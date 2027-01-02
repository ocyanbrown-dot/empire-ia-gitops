## 01/01 : #175 Postiz — consommateur ARGENT câblé, de DÉCIDÉ (1) à RÉPOND (4), EN SERVICE gated sur les clés d'Ocyan (FOCUS point 6)

Postiz (#175, fourche SamurAIGPT/postiz-cheap servie sur le VPS « vole », tranché par Ocyan docs/DECISIONS.md [D-26]) est
un planificateur de publications réseaux sociaux. On bâtit son **consommateur** : un job Nomad client qui lit url + api_key
d'un compte dans le coffre OpenBao **au runtime** et exerce l'API Postiz pour planifier/publier un post. Aucune pièce
maison de module, **aucun secret dans le dépôt ni par le chat**, aucune IP en dur (découverte Nomad + `${meta.maillage_ip}`).

**Câblage coffre (réplique EXACTE du patron coffre-web #229/#179, non réinventé).** Le service s'authentifie à OpenBao
avec son identité de charge Nomad (JWT signé par Nomad → `auth/jwt-nomad/login`, rôle `conso-postiz`, policy « lire
`secret/data/fournisseurs/postiz` »), comme `bao agent` + `depot-cles`. Rôle + policy déclarés dans
`nomad/jobs/openbao.nomad.hcl` (bloc `initialize`, ne rejoue qu'au bootstrap d'un stockage vide) ; sur le vault VIVANT,
l'appliquer UNE fois via `nomad/brouillons/openbao-administration-175-postiz.nomad.hcl` (même patron admin que coffre-web,
idempotent, réversible). Tant que le rôle n'existe pas, le service SERT quand même (`/etat` rend `coffre_ok=0`, rien perdu).

**Preuve métier honnête (prouvé vs gated-clés).** La sonde de travail (`canari-conso-postiz`) interroge le service sur
`/canari` ; le service lit ses clés et fait un **appel authentifié réel** à l'API Postiz (route des posts). Trois états :
- service injoignable → `empire_conso_postiz_repond 0` (descend sous RÉPOND) ;
- **sans clés (réalité d'aujourd'hui)** → `repond 1`, `cles_presentes 0`, et `empire_conso_postiz_publication_ok` **ABSENT** :
  la preuve de travail reste **ILLISIBLE** (règle 3 de la charte, jamais fausse-verte ni fausse-rouge), le module plafonne
  honnêtement à **RÉPOND (4)** ;
- **clés présentes** → `publication_ok 1` (appel Postiz authentifié réussi) ou 0 (échec réel) : le module monte seul à
  4.5 puis 5, ou DÉGRADÉ si l'appel échoue.

Aucun SLI n'est affaibli pour gonfler : l'objectif Sloth mesure la VRAIE fonction (publier via Postiz), pas un `/health`.

**EN SERVICE PLEIN = le « tap » d'Ocyan** (deux gestes, limite « connexion » de [D-37]) :
1. appliquer le rôle `conso-postiz` au vault vivant (lancer le brouillon `openbao-administration-175-postiz`, une fois) ;
2. déposer `secret/data/fournisseurs/postiz` → `url`, `api_key` d'un compte Postiz (par l'assistant coffre, jamais par le chat).
Dès ces deux gestes faits, `empire_conso_postiz_publication_ok` devient lisible et le module monte seul (4.5 → 5).

**Pièces (tout officiel ; zéro module maison) :**
1. `nomad/jobs/conso-postiz.nomad.hcl` — service consommateur (stdlib Python, image officielle `python:3.12-slim` figée,
   réseau host, service Nomad `conso-postiz` sur `${meta.maillage_ip}:8175`). Lit OpenBao au runtime (rôle `conso-postiz`),
   initialise le client Postiz, expose `/healthz`, `/etat`, `/canari`. Sert même gated. `--selftest` hors-ligne.
2. `nomad/jobs/canari-conso-postiz.nomad.hcl` — canari périodique (batch, 30 min, tour, raw_exec) qui sonde le service et
   écrit `empire_conso_postiz_*` dans le collecteur textfile de node_exporter (patron canari-embeddings #195). Non destructeur.
3. `slo/conso-postiz.yaml` — objectif Sloth natif `conso-postiz-travail` (99 %) sur `empire_conso_postiz_publication_ok`
   (absente = ILLISIBLE, patron redisvl #286).
4. `roles/verite/defaults/main.yml` — `conso-postiz` ajouté à `verite_slo` (sinon `slo/conso-postiz.yaml` est élagué avant
   compilation et la sonde Gatus `slo-conso-postiz` n'est pas générée).
5. `docs/SLO_MODULES.json` #175 — fiche neuve ; `preuve.travail = {"sloth": [["conso-postiz","conso-postiz-travail"]]}`,
   `canari` et `repond` sur les mesures textfile (fenêtre 2 h > cadence 30 min).
6. `nomad/jobs/openbao.nomad.hcl` — policy `conso-postiz` (lire `secret/data/fournisseurs/postiz`) + rôle jwt-nomad
   `conso-postiz` (bound_claims `nomad_job_id=conso-postiz`) ajoutés au bloc `initialize` (DR/bootstrap).
7. `nomad/brouillons/openbao-administration-175-postiz.nomad.hcl` — one-shot manuel qui applique ce rôle au vault vivant
   (jamais auto-soumis ; même patron que la version coffre-web, réversible : `bao delete auth/jwt-nomad/role/conso-postiz`).

**Preuve rouge-vert ([F-16]) :** `tests/test_conso_postiz.py` échoue sur main (jobs absents) et passe ici ; il joue le
`--selftest` du service (gated → `publication_ok` absent ; clés + Postiz 200 → `publication_ok=1`, clé jamais en clair ;
Postiz 401 → `publication_ok=0`) et compile le script du canari.

**Réversible** : retirer ces pièces → `slo/conso-postiz.yaml` élagué, jobs non soumis → preuve travail absente → retour à
DÉCIDÉ, aucun autre service touché (le consommateur est neuf, isolé ; le rôle OpenBao neuf ne mute aucun rôle vivant).
