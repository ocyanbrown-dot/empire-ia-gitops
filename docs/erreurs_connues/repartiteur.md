# Erreurs connues : répartiteur Nomad des sessions (route dorée, module 589)

Base d'erreurs connues (Known Error Database, ITIL 4), selon docs/RAPPELS.md [R-15]. Rôle repartiteur, jobs
session-commande, repartiteur-capteur et canari-repartiteur (issue #661).

- Versions : Nomad 2.1.1 (job paramétré, API /v1/job/<id>/dispatch) ; Claude Code (hook PreToolUse, updatedInput) ;
  nfs-kernel-server et nfs-common d'Ubuntu (NFSv4 du noyau).
- Lu le : 20/12 2 h ET, par : session repartiteur-sessions (Claude). Écrit APRÈS la pose du côté tour (serveur NFS,
  hook) : les lignes 7 à 11 ont été mesurées à la pose, pas lues avant. À dire tel quel ([R-16] point 2).
- Sources lues : gh api search/issues sur anthropics/claude-code (« updatedInput PreToolUse » : 234 ; « hooks settings
  reload » : 387) et hashicorp/nomad (« parameterized constraint meta interpolation » : 8) ; titres lus : #105755,
  #109300, #109610, #116348 (claude-code), #12770, #5764 (nomad) ; doc officielle des hooks de Claude Code
  (hookSpecificOutput.updatedInput) ; doc de Nomad (parameterized, dispatch_payload, limite de charge 16 KiB).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | le mode auto refuse les appels après un hook qui rend updatedInput | classement du mode auto sur l'entrée réécrite | récentes | non : claude-rc lance les sessions en bypassPermissions ; à revoir si le mode change | 4 | 1 | 3 | hook sans permissionDecision (il réécrit, il ne décide rien) | tests/test_repartiteur.py (pas de permissionDecision) | anthropics/claude-code #109300 |
| 2 | un hook ajouté n'est pas vu par une session déjà lancée | réglages lus au démarrage | récentes | non mesuré : la session de pose a pris le hook à chaud (20/12 2 h ET, NOMAD_JOB_NAME = session-commande-…/dispatch-…) ; sinon la relance du canari de claude-rc le prend | 2 | 2 | 3 | aucun (relance de claude-rc toutes les 6 h par son canari) | sonde repartiteur-route-doree (commandes par Nomad dans l'heure) | anthropics/claude-code #116348 |
| 3 | la contrainte d'un job paramétré n'interpole pas la méta du dispatch | placement avant l'interpolation | toutes | oui : d'où un job par machine d'origine (session-commande-<origine>, variable origine) | 3 | 3 | 2 | id = name = "session-commande-${var.origine}" | tests/test_repartiteur.py (set_contains) | hashicorp/nomad #12770, #5764 |
| 4 | charge (payload) refusée au-delà de 16 KiB | limite de Nomad | toutes | oui pour une très longue commande | 2 | 2 | 2 | charge compressée (gzip) ; au-delà, route de secours sur place, comptée | tests/test_repartiteur.py (charge sous CHARGE_MAX) | doc de Nomad (dispatch) |
| 5 | les journaux suivis (follow=true) pendent environ 20 s après la fin | flux tenu ouvert | 2.1.1 (mesuré le 20/12) | oui | 2 | 3 | 3 | lecture par décalage (offset), pas follow | canari-repartiteur (code 7 et dossier rendus) | mesuré le 20/12 |
| 6 | Nomad injoignable : la commande ne part pas | serveur ou réseau coupé | toutes | oui | 3 | 2 | 1 | route de secours sur place (jamais un mur), compteur secours, objectif Sloth sur la part secours | slo/repartiteur.yaml | règle d'Ocyan 20/12 « the golden road » |
| 7 | /tmp de la session n'est pas celui de l'hôte | claude-rc tourne dans le chroot du pilote exec | toutes | oui : le dossier temporaire des sessions vit dans ~/.cache/claude-tmp, lié par claude-rc et monté par le job | 3 | 3 | 4 | lien /tmp/claude-<uid> (claude-rc) et bind mount (session-commande) | tests/test_repartiteur.py | mesuré le 20/12 (findmnt) |
| 8 | bind mount refusé sur le client (« permission denied ») | root_squash : root devient nobody, /home/godadmin est en 0750 | toutes | oui avec root_squash | 3 | 3 | 3 | all_squash vers godadmin (anonuid=anongid=1000, même uid partout, lu le 20/12) | tests/test_repartiteur.py | mesuré le 20/12 (stat) |
| 9 | /etc/exports.d absent : export non écrit | dossier non créé par le paquet | Ubuntu 26.04 | oui | 2 | 3 | 1 | dossier créé par le rôle | passage Ansible (échec visible) | mesuré le 20/12 |
| 10 | méta posée sur un nœud introuvable (« Invalid UUID ») | nom du nœud Nomad = nom d'inventaire, pas maillage_nom | toutes | oui | 2 | 3 | 2 | recherche par inventory_hostname ; « No nodes registered » = absent, pas d'échec | passage Ansible | mesuré le 20/12 |
| 11 | client NFS figé quand la tour s'arrête | montage hard | toutes | oui, mais les sessions s'arrêtent avec la tour | 2 | 2 | 2 | x-systemd.automount, nofail, _netdev ; méta fichiers_sessions posée seulement quand une lecture réelle réussit | rôle (test -r avant la méta) | nfs(5) |
| 12 | le VPS (exposé à Internet) verrait le dossier de la tour | export trop large | toutes | non : exports par adresse du maillage, VPS rejeté par nom et par adresse ; job tenu hors de la classe leger | 5 | 1 | 2 | repartiteur_interdits: [vps] | tests/test_repartiteur.py (jamais le VPS) | décision d'Ocyan 20/12 1:54 AM ET |

## 20/12 ~3 h ET (session de reprise)

- Correction de la ligne d'en-tête « mode auto » : la session claude-rc EST en mode auto ; le refus unique d'une commande
  réécrite par le hook (#109300) la touche bien. Claude Code 2.1.353 l'annonce corrigé (changelog), à prouver après la
  relance de claude-rc.
- Méta outils_sessions absente de la tour quand session-commande a reçu sa contrainte : plus aucun nœud éligible.
  Cause : le rôle n'avait pas été rejoué sur la tour après 7905efd. Ordre à tenir : rôle (méta) AVANT le job.
- Le capteur (raw_exec, 64 Mo) ne peut pas porter ansible-playbook (tué par le noyau en 4 s) : ~/.cache/sur-tour.sh sert
  aux lectures courtes seulement ; Ansible part par une commande de session placée sur la tour.
- NFSv4 n'exclut pas un sous-dossier d'un export : tout /home/godadmin exporté = ~/.ssh lisible des portables. Remplacé
  par ~/travail seul, avec subtree_check (sans lui, un identifiant de fichier deviné sort du sous-dossier, exports(5)).
- Le VPS n'accepte la clé que depuis la tour (from= dans authorized_keys) : une commande « ssh vps » placée sur un
  portable échoue. route-nomad envoie ces commandes au job session-commande-<origine>-origine (Ocyan 2:45 AM ET).
