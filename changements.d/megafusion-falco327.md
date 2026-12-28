## Falco #327 : vrai canari de DÉTECTION, pas seulement « Falco répond » (FOCUS point 6)

Ocyan (28/12) : « pour Falco […] elle a retiré le test le plus dur de la fiche avant de le compter terminé. Je le
compterais à refaire. » C'était vrai : la fiche 327 gageait son niveau 5c sur le **bilan passif** (`falco-alerte-tour`
/ `falco-alerte-vps`, qui relisent le journal), ce qui prouve que Falco **tourne et rapporte**, pas qu'il **détecte**.

Ce lot pose le vrai test de détection, sur **les DEUX machines** (tour ET VPS), conformément à l'objectif de la fiche
(« 100 % des écritures canari vues en moins de 1 min sur le VPS et la tour ») :

- **Règle Falco NOTICE** (`roles/falco/templates/regles-empire-ia.yaml.j2`) : « Ecriture canari de detection (Empire
  IA) » vise toute écriture témoin sous `/etc/empire-canari`. Niveau NOTICE (sous le seuil WARNING du bilan : aucune
  alerte à Ocyan). L'écriture témoin est **exclue** de la règle WARNING maison « Ecriture dans un dossier systeme »
  (`and not empire_canari_falco`), donc `falco-alerte` ne vire jamais au rouge à cause du canari.
- **Provocateur + vérificateur** (`nomad/jobs/canari-falco.nomad.hcl`, raw_exec root, horaire, groupes `tour` et
  `vps`) : écrit un témoin sous `/etc/empire-canari`, puis EXIGE dans le journal de `falco-modern-bpf` la ligne NOTICE
  qui cite CE témoin en moins de 1 min, puis retire le témoin (rien de définitif). Verdict → relevé textfile
  node_exporter `empire_falco_canari_ok` + `empire_falco_canari_horodatage` (le scrape pose `machine="tour|vps"`).
  Aucune dépendance Gatus, aucun secret. Non destructeur (patron Trivy #114 / #48 / osquery #112).
- **Fiche 327** (`docs/SLO_MODULES.json`) : la preuve `canari` (5c) exige désormais `empire_falco_canari_ok == 1` frais
  (< 75 min) sur **les deux machines** (`>= bool 2`), au lieu du bilan passif. Le bilan passif reste en liveness
  (installe/démarre/répond) ; l'objectif Sloth `falco-disponible` reste en « répond » (5t/4.5t). Le champ
  `sli_requete` ne dit plus « sonde à poser ».

Vérifié en direct (28/12) : écriture témoin → NOTICE vue en < 1 s sur tour ET vps, 0 alerte WARNING (bilan intact),
`empire_falco_canari_ok{machine="tour"}=1` et `{machine="vps"}=1`, niveau 327 = 5, illisible = 0, degrade = 0. Si la
détection échoue d'un côté, 5c tombe → le module plafonne à 4 (plus de 5 « trop facile »).
