## 02/01 : #47 déport — preuve de travail recâblée sur le vrai travail, fin de l'otage des plafonds eau (FOCUS point 6, module vers EN SERVICE)

Corrige #863 : le module 47 (déport du travail lourd vers la tour) tombait à chaque pointe de CPU parce que sa
`preuve.travail` était câblée sur les **3 plafonds eau PARTAGÉS** (`eau-vps-sous-55`, `eau-tour-sous-85`,
`eau-portable-sous-85`) — la mission du module 328, pas la sienne. Dès qu'une page eau s'allumait, #47 retombait,
que le déport produise ou non. On resserre la mesure sur le VRAI travail : aucun seuil baissé, aucune fenêtre
élargie, `slo/eau.yaml` reste intact.

- **Nouvel objectif Sloth** `deport-lourd-runs-sur-tour` (`slo/deport-lourd.yaml`, déclaré dans `verite_slo`) :
  part des runs finis du flux lourd **routeur-semantique** (pool `eau`) exécutés par la file **eau/tour**
  (`work_queue_name="tour"`), comptés par l'exporteur officiel de Prefect (`prefect_flow_runs_terminal_total`),
  objectif >= 95 %. Total fini par `> 0` ([R-20], pas de NaN sur fenêtre vide).
- **`preuve.travail` de #47 repointée** : `[[deport-lourd, deport-lourd-runs-sur-tour], [eau, eau-vps-sous-55]]` —
  garde « VPS sous sa cible » conservé, les 2 plafonds tour/portable (les otages) retirés. `sli_requete` et
  `verificateur` de #47 mis à jour pour décrire exactement la mesure.
- **Honnêteté du signal** : `prometheus-prefect-exporter` n'expose aucun tag Prefect comme label ; « lourd » est
  porté par le flux lourd nommé `routeur-semantique` (seul travail lourd du déport réellement exposé), le signal
  honnête le plus proche. Élargir à tout « lourd » exigerait un tag/label Prefect « lourd » exposé par l'exporteur.
- **Preuve live** (Prometheus de la tour, 7 j) : 143 runs finis routeur-semantique, 143 sur la file tour, erreur 0
  → 100 % ≥ 95 %, indépendant de la charge CPU globale (fin de l'otage).

Réversible : un objectif Sloth additif + un repointage de preuve ; aucune donnée touchée, aucun plafond modifié.

- Refs #863.
