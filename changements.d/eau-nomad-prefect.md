# Intégration : l'eau = Nomad, Prefect = orchestration (règle R-10)

- [F-03] Ocyan 18/12 18:15Z et 18:16Z : « l'eau, c'est nomade » ; « prefect, c'est bien aussi ». FOCUS.md et
  RAPPELS.md (chargés par Hermes) disent : l'eau = Nomad (répartition de charge) ; Prefect = orchestration.
- Test statique eau_nomad_prefect (ci/regles/regles.py, R-10) : la phrase est dans les deux fichiers et aucun job Nomad
  en service ne lance un worker Prefect. Échantillon fautif attrapé en CI. Test pytest rouge sur main, vert ici.
