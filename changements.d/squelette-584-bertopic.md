## 20/12 01:50Z : session Claude SQUELETTE, module 584 (BERTopic)

FOCUS point 2 (squelette). Issue #523. Lu dans Prometheus de la tour à 01:14Z : module 584 à DÉCIDÉ (1).

- roles/prefect_worker/files/bertopic_groupes.py : déploiement sur la file « tour » (contrainte logicielle : BERTopic
  et les clés Langfuse ne sont donnés qu'au worker linux du job Nomad prefect-worker ; les workers de l'EliteBook
  échouaient) ; lots de 16 textes de 2 000 caractères, 300 s par lot ; cache des vecteurs par empreinte (le même texte
  n'est jamais revectorisé d'une heure à l'autre, squelette).
- slo/bertopic-groupes.yaml : objectif Sloth `bertopic-groupes-regroupe` sur l'exporteur officiel de Prefect ; sonde
  Gatus `slo-bertopic-groupes` (verite_slo).
- docs/SLO_MODULES.json, fiche 584 : preuves nommées jusqu'au travail (canari sans objet, module cadencé).
- docs/erreurs_connues/prefect_worker.md : pannes 35 à 37.
- tests/test_bertopic_en_service.py : rouge sur main, vert sur la tête.
