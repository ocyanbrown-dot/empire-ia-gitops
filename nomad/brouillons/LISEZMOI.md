# Jobs Nomad en attente

Tout fichier de `nomad/jobs/` est soumis seul à Nomad par ansible-pull (toutes les 30 min).
Ici, les jobs qui ne doivent pas encore partir :
- prefect-worker et prefect-worker-portable : Prefect écoute seulement en 127.0.0.1 sur le VPS, et le worker
  systemd prefect-worker-tour tourne déjà. Passer dans `nomad/jobs/` quand l'API Prefect est joignable sur
  le maillage et que l'unité systemd de la tour est arrêtée (sinon deux workers sur la même file).
- openbao-administration : one-shot MANUEL d'administration d'OpenBao (identité admin déjà bootstrappée). Reste ici
  exprès : un minteur de jeton admin `path "*"` ne doit PAS être relancé toutes les 30 min. On le lance à la main pour
  appliquer sur le vault vivant un rôle déclaré après le bootstrap (aujourd'hui : `coffre-web` pour la page web coffre,
  #229/#179), puis `nomad job stop -purge`. Voir l'en-tête du fichier et docs/COFFRE_META_OAUTH.md.
