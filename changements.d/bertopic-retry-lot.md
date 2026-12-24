## 23/12 : #584 BERTopic — reprise par lot sur coupure du relais d'embeddings (issue #755, FOCUS point 2)

- Symptôme : le flux Prefect `bertopic-groupes` finissait en échec (toutes les heures, 11:16→15:16Z) sur
  `ConnectionResetError`/`URLError` **au 1er lot** d'embeddings vers Ollama `nomic-embed-text` (tour:11434, relais
  tailscale serve), sonde `slo-bertopic-groupes` rouge, module #584 bloqué sous 4.0. Cause de fond : la tour saturée
  (placement Nomad #42, corrigé à part) faisait couper des connexions ; le relais peut aussi couper sous charge.
- La reprise de tâche de Prefect (`retries=2`, délais 60s/300s) relance l'exécution ENTIÈRE : deux essais seulement pour
  tout le run, et une coupure tardive gâche tout le travail. `vecteurs()` n'avait AUCUNE reprise par lot : une seule
  coupure sur un lot abandonnait l'exécution.
- Correctif : `vecteurs()` réessaie le MÊME lot jusqu'à `EMBED_ESSAIS_LOT=5` fois avec un recul court
  (`EMBED_RECUL_LOT_S=8` s, croissant) avant d'abandonner. Les lots déjà reçus restent dans le cache JSONL, donc un
  réessai ne recalcule rien (répond aussi au « recalcule au même début » de #755). Complète la reprise de tâche, ne la
  remplace pas.
- Vérifié : `--tester` hors ligne rend `BERTOPIC_OK` ; syntaxe valide. Déployé (branche valide clonée par le flux) après
  fusion. Ne touche ni Hermes, ni traefik, ni les machines. Réversible (deux constantes + une boucle).
- Refs #755.
