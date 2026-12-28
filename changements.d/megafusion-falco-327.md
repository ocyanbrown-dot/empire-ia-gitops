## 28/12 09:58Z : mégafusion vague-2, Falco (#327) poussé EN SERVICE (FOCUS point 6)

Module 327 (Falco + falcosidekick, surveillance des fichiers et du système en temps réel) codifié de 1.0 vers
PROBATION EN SERVICE (4.5), sur des sondes Gatus qui EXISTENT déjà. Aucun secret, aucune dépendance Ocyan.

Il était cloué à 1.0 car la fiche exigeait `copies=5` dont une sonde `canari-falco` jamais posée (→ preuves 2/3/4=0)
et `preuve.travail` restait `a_poser`. Corrigé sur l'existant mesuré en live :

- `slo/falco.yaml` : nouveau SLO `falco / falco-disponible` (SLI = part du temps où les deux moteurs Falco
  (`falco-vps`, `falco-tour`) et le routeur `falcosidekick-vps` répondent tous, lu par Gatus ; objectif 99.0,
  alertes page+ticket).
- `docs/SLO_MODULES.json` (fiche 327) : trio de santé réel (`falco-vps`/`falco-tour`/`falcosidekick-vps`, copies=3) ;
  `preuve.travail` = `{"sloth":[["falco","falco-disponible"]]}` ; canari = détection vive sur `falco-alerte-vps` ET
  `falco-alerte-tour` (verdict frais dans l'heure sur chaque machine, copies=2) ; `sli_requete`/`verificateur` réécrits.
- `roles/verite/defaults/main.yml` : `verite_slo` += `falco` (sinon le SLO est élagué au rendu).

Live à la codification : `empire:module:niveau{numero="327"}`=4.5, illisible=0, dégradé=0,
`slo:sli_error:ratio_rate1h{sloth_service="falco"}`=0, budget 30j=1. Dépôt == live.
