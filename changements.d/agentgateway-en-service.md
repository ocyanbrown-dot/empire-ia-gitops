# Passerelle agentgateway EN SERVICE comme allocation Nomad (bascule témoignée)

FOCUS point 6 (tous les modules EN SERVICE) : la porte LLM unique du VPS (module 169, agentgateway v1.8.1, GLM flash +
budgets par appelant) passe de **job dormant** à **EN SERVICE** — `count = 1`, une allocation placée sur le VPS sert
la porte `5798`. Elle **remplace** le service systemd `--user agentgateway`, arrêté lors de la bascule témoignée :
NOMAD_PARTOUT est enfin respecté pour la porte LLM.

Déroulé sûr (règle permanente : réversibilité + retour prêt, zéro-perte) :
1. **Essai à blanc** : l'image Docker figée tournée sur d'autres ports avec une COPIE de `data.db` — démarrage,
   lecture de la base et readiness confirmés AVANT toute coupure.
2. **Config/secrets** : variable Nomad `nomad/jobs/agentgateway` posée sur le VPS depuis les fichiers 0600 (jamais
   dans Git) ; sha256 de `config_yaml` vérifié identique au fichier vivant.
3. **Bascule** : arrêt du service systemd → l'allocation prend `5798` ; la base de budgets `data.db` est montée au
   même chemin (mêmes octets, continue sans perte) ; contrainte `node.unique.name = vps`.
4. **Retour prêt** : relancer le service systemd + repasser `count = 0`.

Preuve métier : la sonde Gatus `transaction-glm` (slo/agentgateway.yaml) fait un vrai appel GLM flash toutes les
30 min et vérifie la réponse 200 ; elle reste verte à travers la porte Nomad.

Preuve rouge→vert : `tests/test_agentgateway_nomad.py::test_en_service_count_un_sans_meta` — rouge sur main
(`count = 0`, état dormant précédent), vert sur la tête (`count = 1`, toujours aucune contrainte meta).
