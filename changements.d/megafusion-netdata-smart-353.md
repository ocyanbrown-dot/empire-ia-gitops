## 28/12 09:33Z : mégafusion vague-2, Netdata état SMART des disques (#353) poussé EN SERVICE (FOCUS point 6)

Module 353 (Netdata, état SMART des disques, portables du père compris) codifié de 1.0 vers PROBATION EN SERVICE (4.5),
sur les métriques `smartmon_*` déjà collectées (aucune dépendance Ocyan, aucun secret).

- `slo/netdata-smart.yaml` : nouveau SLO `netdata-smart / lectures-smart-recentes` (SLI = lectures `smartctl` récentes,
  `time() - smartmon_smartctl_run < 3600`, objectif 99.0, alertes page+ticket).
- `docs/SLO_MODULES.json` (fiche 353) : preuve installe/démarre/répond recâblée sur `count(smartmon_smartctl_run)` ;
  `preuve.travail` = `{"sloth":[["netdata-smart","lectures-smart-recentes"]]}` ; canari = `smartmon_device_smart_healthy == 1`.
- `roles/verite/defaults/main.yml` : `verite_slo` += `netdata-smart` (sinon le SLO est élagué au rendu).

Live au moment de la codification : `empire:module:niveau{numero="353"}` = 4.5, illisible=0, dégradé=0,
`slo:sli_error:ratio_rate1h{sloth_service="netdata-smart"}` = 0, budget 30j = 1. Dépôt == live.
