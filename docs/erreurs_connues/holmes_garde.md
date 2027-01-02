# Erreurs connues : rôle holmes_garde (HolmesGPT, robusta-dev/holmesgpt, image robustadev/holmes)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) : la ligne « # renovate: » donnait à
Renovate « robustadev/holmes:0.49.0 » comme version, qu'il ne pouvait pas monter. L'image ne change pas : 0.49.0, même
empreinte ; holmes_garde_image garde la même valeur rendue.

- Version figée : roles/holmes_garde/defaults/main.yml (holmes_garde_version)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : renovate.json ; titres seulement.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Renovate ne propose jamais de nouvelle version | nom de l'image dans la valeur lue par Renovate | avant le 19/12 | oui, corrigé ici | 3 | 5 | 5 | étiquette@empreinte seule dans holmes_garde_version | tests/test_renovate_couverture.py | notre installation |
| 2 | Options de « holmes investigate alertmanager » changées | ligne de commande de l'unité | toute montée | oui | 3 | 2 | 3 | aucune encore : lire les notes de version dans la PR de Renovate | à écrire | titres seulement |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 01/01 | `etat/garde_derive_holmes.txt` reste vide (0 octet) : aucune enquête n'a jamais produit de diagnostic, et AUCUNE mesure n'arrivait à Prometheus (« illisible silencieux » : le rôle écrivait un .txt, jamais un .prom). | cause racine non encore confirmée côté VPS (docker/proxy/config) — à lire par `journalctl --user -u holmes-garde@*.service` sur le VPS ; le rôle n'émettait aucune série. | canari ajouté (enquête de l'alerte témoin Watchdog à chaque passage) qui capture rc + diagnostic et les écrit dans le collecteur textfile `empire_holmes_canari_*` (lu par Prometheus) + en clair dans `etat/garde_derive_holmes_canari.txt` (plus de panne silencieuse) ; SLO `slo/holmesgpt.yaml`, fiche #388. |
| 02/01 | HolmesGPT rc=2, diagnostic vide, aucune serie empire_holmes_canari_* : l'option `--config-file` de `investigate alertmanager` est rejetee par la CLI v0.50.0 (« No such option '--config-file'. Did you mean '--config'? »), vue dans etat/garde_derive_holmes_canari.txt. | La CLI HolmesGPT a renomme `--config-file` en `--config`. | holmes-garde@.service.j2 + tasks/main.yml : `--config-file`->`--config` ; test tests/test_holmes_config_flag.py (rouge sur --config-file, vert sur --config). |
