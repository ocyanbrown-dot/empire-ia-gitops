### 7 modules passés EN SERVICE (4.0 → 4.5), prouvés en direct par 15 agents — FOCUS point 6 (modules EN SERVICE selon la charte)

Chaîne de flip complète (slo/<svc>.yaml validé + déclaré dans `verite_slo` + preuve.travail/canari câblées dans la
fiche), chaque module ayant sa preuve métier DÉJÀ verte en direct (mesurée sur Prometheus tour avant écriture) :

- **#585** prometheus-mcp : canari corrigé (`histogram_count(...)` au lieu de la série `_count` absente ; histogramme natif).
- **#32** Event-Driven Ansible : `slo/eda.yaml` (sondes eda-gatus + eda-cobaye vertes).
- **#7** Cloudflare Tunnel + Access : `slo/cloudflare.yaml` (sonde mcp-duet-public, refus Access vert).
- **#361** Garde fait-avec-preuve message final kanban : `slo/garde-final-kanban.yaml`.
- **#131** Plugin Hermes empire-garde-sortie : `slo/garde-sortie.yaml` (OBSERVATION read-only, jamais la config Hermes).
- **#126** Plugin Hermes langfuse : `slo/hermes-langfuse.yaml` (lit Langfuse + passerelle, read-only).
- **#141** SOUL.md règles 31-33 : `slo/soul-regles.yaml` (lit les battements Gatus hermes-regles/charte-chargee, read-only).

Les flips qui OBSERVENT Hermes (#131, #126, #141) sont strictement en lecture seule : aucune touche à Hermes, ~/.hermes
ni GLM (TABOU respecté). Déploiement tour chirurgical (sloth generate + re-render verite + /-/reload), jamais de
reconcile complet.

Comportement inchangé côté code de rôle (aucun `.py`/`.j2` de rôle touché) : des objectifs Sloth déclaratifs et des fiches.
