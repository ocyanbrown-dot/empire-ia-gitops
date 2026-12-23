## 23/12 : câblage du dernier maillon du flip 4.0 → 4.5 — `preuve.travail` des 13 modules frontière (FOCUS point 6, modules vers PROBATION / EN SERVICE)

- Suite directe de la méga-fusion (#747 slo/, #749 verite_slo). Constat vérifié live : les 13 objectifs Sloth étaient
  posés ET chargés (13/13 règles dans Prometheus 100.64.0.2:9095, reload 200), mais le niveau restait bloqué à 4.0 parce
  que la fiche de chaque module gardait `preuve.travail` en placeholder `{"a_poser": "..."}`. Le template
  `roles/verite/templates/regles_verite.yml.j2` lit ce champ pour émettre `empire:preuve:ok{niveau="travail"}`, qu'exige
  `empire:module:niveau` pour accorder 4.5. Sans câblage : objectif chargé, règle qui tourne, case jamais cochée.
- Correctif (additif, réversible) : `docs/SLO_MODULES.json`, les 13 fiches passent
  `preuve.travail = {"sloth": [["<service>", "<service>-travail"]]}` — graphiti #364, gitleaks #9, tunnel-prefect-vps #21,
  wireguard #39, aide #46, renovate #98, atop #331, models-dev #333, molecule #344, ansible-lint #345, lychee #347,
  verite-issues #582, nomad-decouverte #115. Diff chirurgical : seuls les 13 blocs `travail` changent (round-trip JSON
  vérifié identique à vide).
- Déploiement = re-render CHIRURGICAL du seul template verite sur la tour + reload Prometheus. Ne touche NI Nomad NI
  Hermes NI les portables NI les minuteries : ne dégèle PAS le reconciliateur (#714).
- Les fenêtres Sloth (5m→30d) se remplissant avec le temps, la bascule effective peut prendre de quelques minutes à
  quelques heures après le câblage.
- Refs #748.
