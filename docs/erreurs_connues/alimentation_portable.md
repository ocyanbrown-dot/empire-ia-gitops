# Erreurs connues : alimentation_portable (pause et reprise du client Nomad d'un portable Ubuntu sur batterie)

Base d'erreurs connues (Known Error Database, ITIL 4), selon docs/RAPPELS.md [R-15]. Une ligne par panne qui peut nous toucher.

- Version figée : Nomad du rôle nomad (dépôt apt officiel de HashiCorp)
- Lu le : 19/12 10:05 ET, par : session GitOps (intégrateur)
- Sources lues : relevé du passage root de la tour du 19/12 14:17Z (etat/racine_releve_tour.txt) ; site.yml (play des portables Ubuntu, gather_subset min + network)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | API de Nomad appelée sur 127.0.0.1:4646, injoignable | adresse tirée du fait tailscale0, absent quand le cache « smart » ne relève pas les faits réseau ; Nomad n'écoute que sur le maillage | toutes | pas encore (aucun portable Ubuntu dans l'inventaire), même classe que l'échec root de la tour du 19/12 | 3 | 3 | 3 | adresse tirée de l'inventaire (maillage_ip) avant le fait | tests/test_nomad_adresse_inventaire.py | relevé root du 19/12 14:17Z |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 2026-12-19 23:22Z | portable1 : console du noyau inondée par iwl4965 (« BUG_ON idx doesn't match seq control », « Received BA when not expected »), 2528 lignes en 30 min | défaut connu du microcode de la 4965AGN dans l'agrégation 802.11n (accusés par blocs) ; message du gestionnaire d'état d'émission d'iwlegacy, rapports amont depuis 2009 (bugzilla.redhat.com 521931, lkml 2010) | /etc/modprobe.d/iwl4965.conf « options iwl4965 11n_disable=1 » seulement si /sys/module/iwl4965 existe, module rechargé, réglage relu dans /sys ; tests/test_portable_iwl4965.py |
