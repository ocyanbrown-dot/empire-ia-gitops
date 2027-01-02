## 01/01 : registre 602 auto-soin du maillage — l'actionneur (Execute) qui manquait au pilier résilience réseau (FOCUS point 3 — Refs #1110)

Le maillage (Headscale sur le VPS, clients Tailscale) est le substrat de « l'eau » : un nœud qui quitte le maillage n'est
plus joignable par Nomad, sort du rééquilibrage (il n'est plus `candidat_present`) et ne reçoit plus d'agents. Un portable
(EliteBook, Ubuntu WSL2) a reçu « WireGuard désactivé » pendant qu'il travaillait et a quitté le maillage, puis s'est
reconnecté seul — mais RIEN sur le nœud ne le rétablissait ni ne le mesurait par nœud. C'est un trou de résilience.

Cause racine (vérifiée, pas supposée) : le drop observé s'est **ré-soigné seul**, ce qu'une **expiration de clé de nœud**
Headscale ne fait jamais (elle exige une ré-authentification). Les évènements Nomad du nœud `portable_linux`
(`Node heartbeat missed` → `Node reregistered by heartbeat`, 2027-01-01 13:16, 2026-12-31 22:18, 2026-12-28 ×4) et le
fait que son client Nomad est déjà conditionné au secteur (`ConditionACPower`, drain au débranchement) montrent un **drop
local transitoire** (veille/suspend, changement de réseau ou redémarrage de tailscaled), pas une expiration de clé.
Headscale est sain (v0.29.8, service actif, pairs `active` avec chemin direct). Le trou n'est donc pas la détection (elle
existe : `slo/tailscale.yaml`, `slo/wireguard.yaml`, `slo/maillage.yaml`) mais l'**Execute** de la boucle MAPE-K : aucun
veilleur local ne re-up le lien ni ne donne de preuve par nœud.

Le module 602 est cet actionneur, en modules officiels, zéro maison :
1. `nomad/jobs/maillage-autosoin.nomad.hcl` — job Nomad `type = system` (une alloc par client Linux : VPS inclus, EliteBook
   WSL2 inclus), raw_exec root (requis pour `tailscale up` et l'écriture du textfile node_exporter). Chaque
   `maillage_autosoin_intervalle` (300 s), il relève la joignabilité d'un pair du maillage ; si le lien est tombé et que le
   client tailscale est pilotable localement, il lance `tailscale up` (idempotent, réutilise l'état authentifié, AUCUNE clé
   en clair, no-op quand le lien est sain) ; puis il publie `empire_maillage_autosoin_lien` (1/0), `…_reparations_total`,
   `…_reparable` et `…_releve_timestamp_seconds`. Empreinte très légère (boucle qui dort, 20 MHz) pour tenir le VPS
   sous 55 % ([F-18]).
2. `slo/maillage-autosoin.yaml` — objectif Sloth natif `maillage-autosoin-lien` (99 %) sur la part du temps où le lien du
   nœud le pire reste sain (`min(empire_maillage_autosoin_lien)` moyenné sur la fenêtre). Sonde absente = ILLISIBLE.
3. `docs/SLO_MODULES.json` (registre 602) — fiche de la charte, `preuve.travail = {"sloth": [["maillage-autosoin",
   "maillage-autosoin-lien"]]}`, module cadencé à canari `sans_objet`, tous les champs `requis` pleins, `comparaison_marche`
   ([R-25]).
4. `roles/verite/defaults/main.yml` — `maillage-autosoin` ajouté à `verite_slo` (sinon `slo/maillage-autosoin.yaml` est
   élagué avant compilation par Sloth → plafonné à 4.0).

Continuité / réversibilité / zéro-perte : le veilleur ne coupe JAMAIS un lien sain (`tailscale up` seulement si le lien est
tombé, et no-op sinon). Sur les nœuds où le client Tailscale n'est pas pilotable localement (EliteBook WSL2, lien côté
Windows), il mesure seulement (`…_reparable = 0`) sans erreur. Retirer les 4 pièces → `slo/maillage-autosoin.yaml` élagué →
4.5t absent → le module disparaît du calcul, aucun impact sur le maillage (rien n'est retiré du lien existant).

Limite portée à Ocyan : si une clé de nœud Headscale a RÉELLEMENT expiré (nœud hors ligne trop longtemps), le re-up sans
clé ne peut pas réinscrire le nœud — il faut une clé d'inscription neuve créée côté VPS (geste décrit dans la PR).
