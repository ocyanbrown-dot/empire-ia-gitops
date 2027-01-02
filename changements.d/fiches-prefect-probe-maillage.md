## 2027-01-01 : fiches #19/#348 — preuve Prefect réalignée sur la sonde du maillage (FOCUS point 6)

Après le déclouage de Prefect vers le maillage (#1027), la sonde blackbox « canaris » interroge
`http://100.64.0.2:4200/api/health` (via `prefect_api_maillage`) — série `probe_success` VERTE au live. Les fiches
du registre #19 (Prefect serveur) et #348 (Prefect Automations) citaient encore l'ancienne instance
`http://127.0.0.1:4200/api/health`, dont la série est désormais VIDE → composants `illisible` → les deux modules
restaient coincés à 4.5 malgré tous leurs composants verts et stables. Correctif racine : aligner la preuve sur
l'instance réelle de la sonde. Aucun test ni SLI retiré ou affaibli — une adresse périmée laissée par le découplage.

Refs #1060
