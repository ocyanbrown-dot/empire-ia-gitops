### Vague 2 des flips (prouvés en direct par les 15 agents) — FOCUS point 6 (modules EN SERVICE selon la charte)

EN SERVICE (4.0 → 4.5), preuve métier déjà verte en direct :
- **#115** Découverte de services Nomad : canari câblé sur `nomad-services` (slo/verite_slo déjà posés).
- **#12** ansible-lint : travail+canari câblés (jumeau de #345, même SLI live).
- **#582** alertmanager-to-github : canari sur `github_api_requests_total` (issues réelles réussies).
- **#140** audit-doctrine : `slo/audit-doctrine.yaml` (observe charte-chargee + hermes-regles, read-only Hermes).

Correction de niveau honnête (1 → 4 RÉPOND) : des fiches exigeaient `copies: 2` sur une sonde booléenne unique
dont la 2ᵉ sonde n'a jamais été construite (le module répondait mais était mal noté à 1) :
- **#3** Honcho : `preuve.copies` 2 → 1 (plafonné à 4, canari honcho-canari absent).
- **#22** uv : `copies: 1` sur installe/démarre/répond (le worker Prefect tourne via uv).
- **#195** honcho-ollama embeddings : idem (Graphiti consomme ses embeddings, graphiti-preuve verte).

Non appliqués ici, flaggés : **#29** Netdata (ses sondes existent live mais PAS dans le dépôt = drift repo≠live,
à codifier d'abord) ; **#334** (déjà 4.5, monte seul à 5, canari 5c qui flappe — mesurer la cadence avant tout edit).

Comportement inchangé côté code de rôle (aucun `.py`/`.j2` de rôle touché) : objectifs Sloth déclaratifs et fiches.
