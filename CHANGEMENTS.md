# Journal des changements (quoi + pourquoi)

## 2026-12-15 : déclaration des changements faits à la main aujourd'hui

- **Hermes passe sur GLM** (`~/.hermes/config.yaml`, provider ghost, modèle glm-5-3-flash-uncensored).
  Pourquoi : quota Claude épuisé jusqu'au jeudi 17 déc. Copie de l'ancien fichier : `config.yaml.avant-glm-20261215`.
  Retour jeudi : `modele_actif: claude`.
- **Tunnel `prefect-tunnel-tour`** (VPS, autossh `-R 4200`).
  Pourquoi : le VPS est bridé à 30 % de CPU par Hostinger ; la tour (4 cœurs) doit prendre le calcul via Prefect.
- **Worker `prefect-worker-tour`** (tour, uv + Prefect 3.9.8, pool `tour`, linger).
  Pourquoi : même raison, répartir la charge.
- **Création de ce dépôt.**
  Pourquoi : arrêter la dérive due aux changements faits à la main par SSH.
