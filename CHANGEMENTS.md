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

## 2026-12-15 : répartition sur tous les appareils (déclarée, pas appliquée)

- **Nomad** (serveur sur la tour, clients tour, VPS, portable) et **Headscale + Tailscale** (maillage privé).
  Pourquoi : Ocyan veut que le système s'étende tout seul sur chaque appareil connecté, au lieu de dépendre d'une seule machine.
- **Portable** : pool Nomad `portable`, priorité basse, calcule seulement sur le secteur.
  Pourquoi : Ocyan demande d'inclure le portable ; la batterie ne doit pas être vidée.
- **iPhone** : membres du maillage seulement. Pourquoi : iOS ne fait pas tourner d'agent Nomad.

## 15/12 : nettoyage de la ligne de base
La ligne de base de ~/empire-ia a pris 28707 fichiers au lieu d'environ 523, car Git a suivi des dossiers de copies de sauvegarde et de cache entiers.
Le bloc amorcage/bloc_nettoyage.txt les sort de Git (git rm --cached, les fichiers restent sur le disque), complète .gitignore et relance un --check.
