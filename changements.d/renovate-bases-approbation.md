## Intégration : Renovate ne monte plus une base de données sans approbation

Règle ajoutée à renovate.json : toute image qui garde des données (FalkorDB, Redis, Valkey, Postgres, ClickHouse, etc.)
attend une approbation dans le tableau de Renovate avant même d'ouvrir sa PR, quel que soit le type de montée. Cause :
la montée #73 de FalkorDB 4 à 6 a fusionné le 17/12 et la 6.2.1 ne relisait pas le volume de la v4 (PR 86 et 87).
