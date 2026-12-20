# Erreurs connues : OpenBao (openbao/openbao)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15].
Chantier ROUTE NATURELLE, pièce 2 (issue #643 ; Ocyan 20/12 00:42Z « il faut pas que ça rentre dans des murs »).

- Version figée : 2.7.4 (image officielle openbao/openbao:2.7.4 figée par empreinte, nomad/jobs/openbao.nomad.hcl)
- Lu le : 20/12 01:50Z, par : session modules (Claude), chantier route naturelle
- Sources lues :
  - issues : gh api search/issues sur openbao/openbao : « nomad » (11), « static seal » (67, 6 premiers titres lus),
    « raft single node docker » (11), « jwt auth jwks_url » (8), « mlock docker » (19) ; texte lu pour #4431 (static
    seal en production), #4202 (forme JSON de initialize), #4484 (clé retirée du JWKS encore acceptée), #4690 (fsync raft)
  - notes de version : 2.7.3 et 2.7.4 (17/12/2026)
  - doc : website/content/docs du tag v2.7.4 (seal static, initialize, auth jwt, agent et proxy) ; doc Nomad 2.1.x
    configuration/vault et job-specification/vault ; code Nomad v2.1.1 client/vaultclient/vaultclient.go
  - failles connues : Trivy (job trivy du dépôt) à la prochaine passe

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | coffre scellé après chaque redémarrage, personne pour le desceller | scellement Shamir par défaut : les parts de clé sont demandées à la main | toutes | oui sans réglage : un job Nomad redémarre seul | 5 | 5 | 1 | seal "static" (clé de 32 octets générée une fois par le contrôleur, rangée dans la variable Nomad nomad/jobs/openbao, rendue par le gabarit) | tests/test_openbao.py (scellement_statique) | doc seal static ; #4431 |
| 2 | initialisation qui demande une étape à Ocyan (bao operator init, jeton racine) | initialisation manuelle par défaut | toutes | oui sans réglage | 4 | 5 | 1 | bloc initialize (auto-initialisation déclarative, une seule fois sur un stockage vide), forme HCL | tests/test_openbao.py (auto_initialisation_hcl) | doc initialize ; #4202 |
| 3 | bloc initialize ignoré ou mal lu | la forme JSON documentée ne s'analyse pas (clés de requête en champs inconnus) | 2.x | oui si JSON : on écrit la forme HCL | 3 | 3 | 3 | forme HCL seulement | tests/test_openbao.py (auto_initialisation_hcl) | #4202 (ouverte) |
| 4 | état initialisé perdu après une coupure de courant | raft : pas de fsync du dossier parent à l'amorçage et aux instantanés | 2.7.x | oui : la tour peut perdre le courant | 4 | 2 | 4 | instantanés raft sauvegardés (restic, plus tard) ; l'auto-initialisation recrée le même état déclaratif sur un stockage vide | — | #4690 (ouverte) |
| 5 | une clé retirée du JWKS de Nomad reste acceptée jusqu'à un kid inconnu | cache des clés de jwks_url | 2.x | faible : Nomad tourne ses clés rarement, les jetons ont un exp | 2 | 2 | 4 | jetons à durée de vie (ttl de l'identité) | — | #4484 (ouverte) |
| 6 | avertissement « unknown or unsupported field disable_mlock » | OpenBao n'utilise plus mlock depuis 2.0.0 (guide de migration : retirer disable_mlock) | 2.x | oui si on recopie une config de Vault | 1 | 4 | 1 | aucun disable_mlock dans la config, aucune capacité IPC_LOCK (essai local du 20/12 01:47Z : avertissement vu, retiré) | tests/test_openbao.py | doc guides/migration ; essai local |
| 7 | conteneur en pont de la tour sans réponse de l'adresse du maillage de la tour | retour vers l'adresse Tailscale de l'hôte depuis le pont Docker | Nomad 2.1.1, tour | oui : OpenBao écoute sur 100.64.0.2 | 3 | 4 | 3 | network_mode = "host" pour OpenBao et son canari (docs/erreurs_connues/nomad.md R4) | tests/test_openbao.py | essai route-reseau du 20/12 01:10Z |
| 8 | tâche Nomad tuée « failed to login with JWT: context canceled » au renouvellement | renouvellement du jeton Vault au TTL max (bloc vault de Nomad) | Nomad 2.0.7 et plus | à vérifier : touche le bloc vault natif de Nomad, pas l'Agent | 3 | 2 | 4 | canari par OpenBao Agent (auto-auth JWT), indépendant du renouvellement de Nomad | canari-openbao | hashicorp/nomad#28774, #28843, #28877 |
| 9 | stockage qui refuse de se desceller pour toujours après un premier démarrage raté | une requête du bloc initialize échoue (ex. config JWT dont la lecture du JWKS échoue si Nomad ne répond pas) ; le marqueur core/status/self-init reste | 2.5 et plus | oui : Nomad peut être en train de redémarrer au premier démarrage d'OpenBao | 5 | 2 | 3 | skip_jwks_validation = true dans auth/jwt-nomad/config ; aucune requête qui dépend du réseau | tests/test_openbao.py (jwks_sans_validation) | CHANGELOG GH-2908 ; doc auth/jwt |
| 10 | journal d'audit jamais allumé, sans erreur visible | la création d'un appareil d'audit par l'API est refusée par défaut (restrictions de l'API, même pendant l'auto-initialisation) | 2.x | oui : vu à l'essai local du 20/12 01:53Z (requête avec allow_failure, aucun appareil) | 3 | 5 | 4 | strophe déclarative audit "file" "sortie" (doc configuration/audit) | tests/test_openbao.py (audit_declaratif) | doc self-init (« audit device creation still apply ») ; essai local |
| 11 | jeton refusé par la méthode JWT (mur) | bound_issuer posé alors qu'un jeton signé avant oidc_issuer n'a pas de claim iss (vu sur prometheus-mcp le 20/12 01:48Z : iss absent) | toutes | oui pendant la bascule d'émetteur | 3 | 3 | 3 | pas de bound_issuer : signature par la clé de Nomad (jwks_url) et audience « openbao » suffisent | tests/test_openbao.py | essai local du 20/12 01:48Z |
| 12 | clé de scellement illisible (« unknown encoding for AES-256 key ») | l'encodage est deviné par la longueur : une fin de ligne fait 65 caractères au lieu de 64 | toutes | oui si la clé passe par un fichier | 4 | 2 | 2 | clé hexadécimale de 64 caractères, passée par une variable d'environnement (env://), coupée par trim dans le play | tests/test_openbao.py (scellement_statique) | openbao/go-kms-wrapping wrappers/static/static.go |
| 13 | nouveau rôle ou nouvelle politique jamais appliqués | le bloc initialize ne joue qu'une fois, sur un stockage vide | toutes | oui dès qu'on ajoute un rôle (passerelle, pièce 3) | 2 | 4 | 2 | rôle « administration » lié au seul job openbao-administration (identité de charge) pour les changements suivants | — | doc self-init |


Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|

## Compatibilité Nomad 2.1.1 + OpenBao 2.7.4 (bloc vault, gabarits, identité de charge)

Essais réels du 20/12 sur la tour (image openbao/openbao:2.7.4, Nomad v2.1.1) :

| essai | résultat | preuve |
|---|---|---|
| JWT d'identité de charge Nomad (job prometheus-mcp) accepté par la méthode jwt-nomad (jwks_url de Nomad, user_claim /nomad_job_id, claim_mappings) | oui : politiques default + nomad-taches, métadonnées nomad_job_id, nomad_namespace, nomad_task, TTL 1800 s | essai local 01:48Z |
| OpenBao Agent : auto-auth jwt (fichier du JWT de Nomad) + gabarit secret/data/canari, exit_after_auth | oui : « route-naturelle » rendu | essai local 01:48Z ; job canari-openbao (toutes les heures) |
| scellement statique + auto-initialisation HCL, redémarrage du conteneur | oui : initialisé, descellé seul après redémarrage, jeton racine révoqué | essai local 01:53Z |
| bloc vault natif de Nomad (client vault avec jwt_auth_backend_path, serveur default_identity aud « openbao ») + gabarit « with secret » | à lire : job canari-openbao-nomad, soumis dans une PR de suite une fois le bloc vault du rôle nomad appliqué par la réconciliation racine (avant, nomad job plan refuse « Vault "default" not enabled but used in the job » et fait échouer tout le play « Jobs Nomad », vu le 20/12 02:04Z) | nomad_nomad_job_summary_complete{parent_id="canari-openbao-nomad"} |

Ce que Nomad demande à OpenBao (code Nomad v2.1.1 client/vaultclient) : seulement auth/<chemin>/login, puis
renouvellement par auth/token/renew-self ; aucune API propre à Vault Enterprise. Pannes de Nomad côté Vault connues :
hashicorp/nomad#28774, #28843, #28855 (ligne 8).
