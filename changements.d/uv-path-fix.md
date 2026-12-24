# canari-uv-prefect : chemin raw_exec + fiche 22 sli_requete

FOCUS point 6.

- Corrige le chemin du script de la tâche `verifie` (raw_exec) du canari #22 uv :
  `/local/verifie.sh` → `${NOMAD_TASK_DIR}/verifie.sh`. raw_exec ne remappe pas
  `/local` (pas de chroot, contrairement à docker) ; sans ça la tâche sort en
  Exit 127 et le battement Gatus n'est jamais poussé.
- Fiche 22 (uv) : `sli_requete` décrit désormais la sonde `uv-prefect-tour`
  construite, live et verte (battement Gatus toutes les 30 min, `uv tool list`
  = version figée de Prefect), au lieu du placeholder « sonde à poser ». Ça lève
  la porte de complétude qui plafonnait le module à 4.0 ; le module atteint 4.5
  (PROBATION) en live.
