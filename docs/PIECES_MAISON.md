# Pièces maison : chaque famille et le module officiel qui la remplace

Ocyan 17/12 14:01 UTC : « comment enlever l'entièreté des pièces maison MAINTENANT. les supprimer pour toujours. (les
répertoriés quand même pour voir pour chacun le module officiel qui le remplace.) … je veux plus aucune pièce maison. »

Le bloc `amorcage/zero_maison.sh` lit ce tableau. Pour chaque pièce trouvée sur le VPS et la tour, il écrit dans
`etat/pieces_maison.md` : ce qu'elle faisait, le module officiel qui la remplace, et si ce module est déjà en service
(sonde Gatus verte). Une pièce qui tournait (unité systemd, cron, Hermes) et dont le remplaçant n'est pas en service
devient une ligne « TROU », et chaque TROU devient un lot.

Suivi à chaque passage (docs/RAPPELS.md, Ocyan 17/12 15:41) : `etat/pieces_maison_suivi.md` donne, pour chaque pièce
retirée qui tournait, « REMPLACÉE » (remplaçant au niveau 5 EN SERVICE de la charte), « RÉPOND » (remplaçant au
niveau 4) ou « TROU », avec le niveau et sa preuve. Écrit par `suivi_pieces.py`, appelé par le compte des modules.

Le premier motif qui correspond au nom du fichier gagne. Étoiles : non revérifiées le 17/12, sauf osquery.

| motif (glob) | ce que la pièce faisait | module officiel qui la remplace | sonde Gatus du remplaçant |
|---|---|---|---|
| `*.bak*` | copie de sauvegarde d'un script | aucun : l'historique git garde chaque version | - |
| `*~` | copie de sauvegarde d'un éditeur | aucun : l'historique git garde chaque version | - |
| `*.avant-*` | copie avant modification | aucun : l'historique git garde chaque version | - |
| `*.propose-*` | proposition de modification jamais appliquée | aucun : l'historique git garde chaque version | - |
| `routeur_semantique*` | classe chaque message vers une ligne de config/frustrations_ocyan.md et repère les refus probables (vole/, 127.0.0.1:5817, appelé par les crochets de Hermes, routeur_modeles.py et le proxy LiteLLM) ; 1,37 Gio de swap, le 1er du VPS (etat/swap_vps.txt, 19/12) | vLLM Semantic Router (vllm-project/semantic-router ★6 771, Apache-2.0, dernier commit le 19/12, registre 306, décidé par Ocyan 16/12 17:13 et 19/12 05:57Z) en job Nomad hors du VPS ; issue #19, lot 2 | - |
| `eau_cause*` | CPU de chaque unité systemd, système et --user, écrit dans etat/eau_cause_*.txt ; 2,69 % du VPS, la 1re pièce du VPS (etat/eau_cause_vps.txt, 19/12 00:55) | cAdvisor (google/cadvisor ★19 601, module 368, oui d'Ocyan 19/12 06:14Z) en job Nomad system, règle service_systemd:cpu:coeurs (PR #288, session GitOps) : une seule source pour ce chiffre ([F-26]). Écartés le 19/12 : systemd_exporter (unit_cpu_seconds_total décrit mais plus collecté depuis 0.6.0, « Remove use of cgroups #105 », code lu), process-exporter (regroupe par nom de processus, dernier commit le 21/04/2025) ; issue #19 | - |
| `generer_masque*` | liste les fichiers de secrets de ~/.hermes, ~/empire-ia et ~/duet que le connecteur mcp-duet doit cacher (masque.json) ; 1,06 % du VPS | gitleaks (gitleaks/gitleaks ★31 933, registre 9) appelé directement ; issue #19, lot 3 | - |
| `empire-garde-sortie*` | plugin de Hermes (crochet transform_llm_output) qui ajoute une ligne « GARDE » à une réponse sans identifiant de tâche ou qui contredit une sonde verte (rôle hermes_plugins, ADR 0013) | garde de sortie de la porte LLM unique ([F-23], LiteLLM derrière agentgateway) ; déclaré maison dans hermes_plugins_actifs (policy/hermes_plugins) ; issue #19 | - |
| `empire-glm*` | plugin de Hermes, commande /glm : une réponse de GLM flash sans changer le cerveau de la session (hors dépôt, ~/.hermes/plugins) | commande native /model de Hermes sur le fournisseur ghost déjà déclaré (à confirmer dans la doc de Hermes) ; déclaré maison dans hermes_plugins_actifs ; issue #19 | - |
| `masque_gitleaks*` | même travail du côté du connecteur ; 0,89 % du VPS | gitleaks appelé directement ; issue #19, lot 3 | - |
| `pointer*` | rejoue les vérifications des lots 1-10 à 41-50 et pousse les battements Gatus (la ligne l09 vise Phoenix, retiré) ; 0,31 % du VPS | sondes Gatus (TwiN/gatus ★13 174) et blackbox_exporter directes ; une ligne dont le module est retiré sort avec lui ; issue #19, lot 3 | gatus |
| `porte_proxy*` | proxy maison de la porte 5799 (/opt/porte) | agentgateway (agentgateway/agentgateway), décision 3 ([F-23]) ; session passage (#49) | agentgateway |
| `admission*` | refus des tâches quand la charge est haute | limites de concurrence Prefect sur le pool eau (PrefectHQ/prefect ★20k) | prefect-worker-vps |
| `alarme_file_gelee*` | relance du dépileur quand la file semble gelée | Prefect (les runs en retard deviennent Late et se relancent) + alerte Gatus/ntfy | prefect-worker-vps |
| `reset_bras*` | dépileur de la file de tâches Claude | pool Prefect eau + Hermes kanban (NousResearch/hermes-agent) | prefect-worker-vps |
| `*bras*` | gestion des « bras » (tâches Claude parallèles) | pool Prefect eau + Hermes kanban | prefect-worker-vps |
| `kanban_*` | ordres dans le kanban | Hermes kanban (NousResearch/hermes-agent) | hermes |
| `*ordre*` | transmission d'ordres à Hermes | Hermes kanban + API Hermes 8642 | hermes |
| `*ouvrier*` | choix du modèle ou du rôle d'un ouvrier | profils et skills Hermes (NousResearch/hermes-agent) | hermes |
| `lot_direct*` | lancement direct d'un lot | Prefect deployment run (PrefectHQ/prefect) | prefect-worker-vps |
| `enchainer_etape*` | enchaînement des étapes | flux Prefect reel (PrefectHQ/prefect) | flux-reel |
| `main_doeuvre*` | répartition du travail | pool Prefect eau | prefect-worker-vps |
| `eau_mesure*` | mesure de l'eau : écrit etat/eau.txt (CPU de chaque machine contre son plafond, lu dans Prometheus depuis le 19/12) et pousse les sondes eau-* | page Backstage de chaque module avec le plugin Prometheus (OUI/NON en direct, backstage/community-plugins) + alertes de brûlure Sloth de slo/eau.yaml (slok/sloth) envoyées par Alertmanager à ntfy ; eau_mesure.py est retiré dans le lot où ce remplaçant est prouvé au niveau 5 de la charte, pas avant (issue #232, Ocyan 19/12 03:22Z « eau.txt c du homemade non? ») | slo-eau-alertes |
| `dossier_tache*` | dossier d'une tâche | Prefect (artefacts de run) | prefect-worker-vps |
| `guichet*` | guichet d'ordres | Hermes kanban | hermes |
| `bascule_*` | passage Claude ↔ GLM | claude-code-router (musistudio/claude-code-router ★25k) + agentgateway (agentgateway/agentgateway) | agentgateway |
| `glm_*` | appels et porte GLM | agentgateway (agentgateway/agentgateway) | agentgateway |
| `pupitre_glm*` | réglages GLM | agentgateway | agentgateway |
| `routeur_*` | routage des modèles | claude-code-router + models.dev (sst/models.dev) | agentgateway |
| `cascade*` | cascade de modèles | claude-code-router | agentgateway |
| `*budget*` | plafond de dépense | agentgateway (limites de débit et de jetons) + onWatch | onwatch |
| `*plafond*` | plafond de dépense | agentgateway + onWatch | onwatch |
| `*cout*` | mesure du coût | Langfuse (langfuse/langfuse ★20k) + onWatch | langfuse |
| `*fuites*` | mesure des fuites de quota | Langfuse + onWatch | langfuse |
| `garde_ghost*` | coupure quand Ghost est plein | agentgateway : budgets par appelant (llm.policies.apiKey, ADR 0012) ; garde_ghost.py reste en 2e barrière jusqu'à ce que la sonde soit verte une semaine | canari-budget-bascule |
| `garde_depense*` | garde de dépense API | agentgateway | agentgateway |
| `etat_services_ghost*` | état de Ghost | onWatch | onwatch |
| `mesure_glm*` | mesure GLM | Langfuse | langfuse |
| `juge_*` | juge des Reels | évaluateurs Langfuse (LLM juge) | langfuse |
| `*juge*` | instruments du juge | évaluateurs Langfuse | langfuse |
| `evaluateurs_*` | évaluateurs de traces | évaluateurs Langfuse | langfuse |
| `distiller_appels*` | appels répétés transformés en squelette | Langfuse (traces) + cache des tâches Prefect | langfuse |
| `*refus*` | apprentissage des refus | Langfuse (jeu de données) + DSPy (stanfordnlp/dspy ★25k) | langfuse |
| `insights_*` | ce qui marche | Langfuse (tableaux de bord) | langfuse |
| `retention_langfuse*` | rétention Langfuse | réglage de rétention de Langfuse | langfuse |
| `verdict_*` | verdicts d'Ocyan | jeu de données Langfuse avec score humain | langfuse |
| `prod_reels*` | production des Reels | flux Prefect reel (lot 10d) | flux-reel |
| `rendre_*` | rendu des Reels | flux Prefect reel, étape montage | flux-reel |
| `publier_*` | publication | flux Prefect reel, étape publication (API Meta officielle) | flux-reel |
| `*stories*` | stories | flux Prefect reel, étape stories | flux-reel |
| `productions*` | suivi des productions | flux Prefect reel + Langfuse | flux-reel |
| `deposer_prod*` | dépôt des fichiers produits | flux Prefect reel | flux-reel |
| `multidiffuser*` | multidiffusion | flux Prefect reel, étape publication | flux-reel |
| `tiktok_*` | TikTok | flux Prefect reel + API TikTok officielle | flux-reel |
| `youtube_*` | YouTube | flux Prefect reel + API YouTube officielle | flux-reel |
| `meta_*` | jetons Meta | flux Prefect reel + API Meta officielle | flux-reel |
| `installer_meta*` | installation Meta | API Meta officielle | flux-reel |
| `*wow*` | chaîne de vente | flux Prefect reel | flux-reel |
| `tempo_librosa*` | tempo de la musique | librosa (librosa/librosa) dans le flux Prefect reel | flux-reel |
| `copie_medias*` | copie des médias | flux Prefect reel | flux-reel |
| `notif_*` | notifications | ntfy (binwiederhier/ntfy ★25k) via Gatus | gatus |
| `repondeur_mots_cles*` | réponses aux DM par mots-clés | Eversell (seul répondeur DM) | - |
| `parole_bot*` | bot de parole | passerelle Telegram de Hermes | hermes |
| `voix_*` | voix Telegram | passerelle Telegram de Hermes | hermes |
| `telegram*` | Telegram | passerelle Telegram de Hermes | hermes |
| `whatsapp_*` | WhatsApp | passerelle WhatsApp de Hermes | hermes |
| `stt_local*` | voix vers texte | whisper.cpp (ggml-org/whisper.cpp ★40k) | - |
| `tts_local*` | texte vers voix | Piper (rhasspy/piper) | - |
| `graphrag_*` | GraphRAG | GraphRAG (microsoft/graphrag ★25k) | - |
| `*ingestion*` | ingestion en mémoire | Honcho (plastic-labs/honcho) | honcho |
| `ingerer_*` | ingestion en mémoire | Honcho | honcho |
| `importer_*` | import de transcriptions | Honcho | honcho |
| `hermes_memoire*` | mémoire Hermes | Honcho | honcho |
| `chercher_existant*` | recherche dans la mémoire | Honcho | honcho |
| `apres_ingestion*` | après ingestion | Honcho | honcho |
| `export_parole*` | export des paroles | Honcho | honcho |
| `maillage_*` | maillage des machines | Headscale (juanfont/headscale) + NATS (nats-io/nats-server) | headscale |
| `ruche_*` | portables dans la ruche | Headscale + Nomad (hashicorp/nomad) | nomad |
| `nats_*` | NATS | NATS (nats-io/nats-server) | nats |
| `jumeler_*` | jumelage iPhone | Headscale | headscale |
| `tour_controle*` | contrôle de la tour | Nomad | nomad |
| `*acces*` | accès aux machines | Headscale + MCP officiels | headscale |
| `mcp_commande*` | commande MCP | MCP officiels | - |
| `hermes_commande*` | commande Hermes | API Hermes 8642 | hermes |
| `c2_reponse_hermes*` | réponse de Hermes | API Hermes 8642 | hermes |
| `*dos_tourne*` | détection d'agent qui tourne le dos | Langfuse (traces) + Gatus | langfuse |
| `traduc*` | traduction | étape LLM du flux Prefect reel | flux-reel |
| `module_traduction*` | traduction | étape LLM du flux Prefect reel | flux-reel |
| `preuve_*` | preuve qu'une chose marche | Gatus (TwiN/gatus ★8k) + Molecule en CI | gatus |
| `test_*` | test | Molecule (ansible/molecule) en CI | - |
| `verif_*` | vérification | Gatus | gatus |
| `rejouer_preuve*` | rejouer une preuve | Gatus | gatus |
| `recensement_preuves*` | recensement des preuves | Gatus | gatus |
| `audit_*` | audit | osquery (osquery/osquery ★23 879) + Conftest (open-policy-agent/conftest) | osquery |
| `sonde*` | sonde | Gatus | gatus |
| `*sonde*` | sonde | Gatus | gatus |
| `stats_state_db*` | statistiques | Gatus + Langfuse | gatus |
| `couverture_*` | couverture | Gatus | gatus |
| `controle_*` | contrôle | Gatus | gatus |
| `derive_check*` | dérive de configuration | ansible-pull (mode vérification) + etckeeper | gitops |
| `gitops_*` | GitOps maison | ansible-pull (ansible/ansible) | gitops |
| `etat_autocommit*` | commit automatique de l'état | rôle etat_runtime (git + gitleaks, index privé) via ansible-pull ; ADR 0010 (~/empire-ia/docs/adr/0010-etat-runtime-role-ansible.md) ; etckeeper écarté (git add -A masquerait la dérive) | gitops |
| `backup-mirror*` | sauvegarde | restic (restic/restic ★28k), rôle restic_sauvegarde | sauvegarde-restic |
| `ecrire_atomique*` | écriture atomique | module copy d'Ansible | - |
| `coeur*` | boucle principale de Hermes | cron et skills de Hermes + horaires Prefect | hermes |
| `conscience*` | auto-surveillance | Gatus + ntfy | gatus |
| `evolution*` | auto-amélioration | DSPy + GEPA sur les jeux de données Langfuse (registre 261, pas encore installés : TROU) | - |
| `boucle*` | boucle de décision | horaires Prefect + cron de Hermes | hermes |
| `autonomie*` | autonomie | cron de Hermes | hermes |
| `reveil_*` | réveil de Hermes | cron de Hermes + systemd Restart= | hermes |
| `trone_*` | redémarrage de Hermes | systemd Restart= | hermes |
| `bon_matin*` | message du matin | cron de Hermes | hermes |
| `rituel_*` | rituel du soir | cron de Hermes | hermes |
| `chiffre_matin*` | chiffres du matin | cron de Hermes | hermes |
| `*consigne*` | consignes | fichier de règles chargé par Hermes à chaque démarrage | hermes |
| `crochet_*` | crochets | hooks de Hermes | hermes |
| `regles_*` | règles permanentes | fichier de règles chargé par Hermes | hermes |
| `loi_*` | règles | fichier de règles chargé par Hermes | hermes |
| `garde_*` | gardes | OPA (open-policy-agent/opa) | - |
| `juridiction*` | règles | OPA | - |
| `verrou_*` | verrous | limites de concurrence Prefect | prefect-worker-vps |
| `contradicteur*` | contradicteur | évaluateurs Langfuse | langfuse |
| `verifier_contradicteur*` | contradicteur | évaluateurs Langfuse | langfuse |
| `defauts*` | défauts | Gatus + ntfy | gatus |
| `capa*` | actions correctives | Gatus + ntfy | gatus |
| `vermines*` | vermines | Gatus + ntfy | gatus |
| `rapport_*` | rapports | Gatus + Langfuse | gatus |
| `sentinelle_*` | sentinelle | Gatus + ntfy | gatus |
| `rien_endormi*` | rien d'endormi | Gatus | gatus |
| `battements_*` | battements | Gatus (heartbeat) | gatus |
| `alarme_*` | alarmes | Gatus + ntfy | gatus |
| `condition_manquante*` | condition manquante | Gatus | gatus |
| `journal*` | journal | journald + Langfuse | - |
| `consolidation*` | consolidation | Honcho | honcho |
| `boucles_ouvertes*` | boucles ouvertes | Hermes kanban | hermes |
| `decision_ocyan*` | décisions d'Ocyan | registre dans le dépôt GitOps | - |
| `registre_*` | registre | registre dans le dépôt GitOps + Gatus | gatus |
| `inventaire*` | inventaire | osquery | osquery |
| `compteur_*` | compteurs | Gatus + Langfuse | gatus |
| `releve_clics*` | clics | LinkTwin | - |
| `utm_*` | UTM | LinkTwin | - |
| `sonde_boutique*` | boutique | Gatus | gatus |
| `sessions_claude*` | sessions Claude | Langfuse | langfuse |
| `hermes_sessions*` | sessions Hermes | Langfuse | langfuse |
| `ootto_*` | Ootto la nuit | cron de Hermes | hermes |
| `opus_du_roi*` | appel Opus | claude-code-router | agentgateway |
| `yolo_*` | permissions | réglages officiels de Claude Code | - |
| `*.ps1` | script Windows | stratégies Windows appliquées une fois (lot portable) | - |
| `*fiche-empire*` | module Tech Insights maison de la PR #241 (plugins/tech-insights-backend-module-fiche-empire, jamais fusionné, retiré de la branche le 19/12) : un fait par champ de la fiche de la charte, la valeur telle quelle de l'annotation empire-ia/<champ> des 13 champs, pour les contrôles « Fiche : <champ> » et la porte « EN SERVICE permis (fiche complète) » de l'onglet Tech Insights de Backstage | TROU : aucun récupérateur de faits officiel ne rend la valeur d'une annotation choisie. Vérifiés le 19/12 sur le code publié : les trois intégrés de @backstage-community/plugin-tech-insights-backend 3.4.0 (backstage/community-plugins) rendent des booléens fixes (entityMetadataFactRetriever : hasTitle, hasDescription, hasTags ; entityOwnershipFactRetriever : hasOwner, hasGroupOwner ; techdocsFactRetriever : présence de backstage.io/techdocs-ref et techdocs-entity), aucune option ; -backend-module-jsonfc 0.12.1 vérifie des faits, n'en produit pas ; le README officiel renvoie à un module maison (techInsightsFactRetrieversExtensionPoint) ; @alithya-oss/…-module-catalog-entities 0.1.2 ne lit que les définitions d'API. Candidat officiel pour le lot suivant : @red-hat-developer-hub/backstage-plugin-scorecard-backend-module-catalog 0.4.0 (redhat-developer/rhdh-plugins, plugin Scorecard et non Tech Insights) : champ requis et liste de valeurs par configuration, chemin metadata.annotations.empire-ia/<champ> lisible (clé sans point) ; il ne sait faire ni le canari exigé sauf type cadencé ni la porte qui réunit les 13 champs. En attendant, la règle de la fiche complète reste gardée par policy/registre/fiche.rego (Conftest) et fiche_manquante() de compte_modules.py | - |
| `*` | (à décrire : lire la pièce) | à désigner | - |

## Retraits faits par le dépôt

Pièces dont l'unité tournait et que ce dépôt a retirées (rôle modules_retires, inventory/hosts.yml). `suivi_pieces.py`
les compte comme « active » même si l'inventaire du lot zéro maison ne les a pas vues tourner : le verdict (REMPLACÉE,
RÉPOND ou TROU) vient du motif du tableau ci-dessus, jamais de cette liste.

| pièce retirée | machine | ce qu'elle faisait | unités retirées | décision |
|---|---|---|---|---|
| ~/empire-ia/scripts/evolution.py | vps | auto-amélioration (traits) | evolution-traits.timer, evolution-traits.service | ADR 0011 (17/12) |
| ~/empire-ia/porte/tests/sentinelle_porte.sh | vps | garde de la porte 5799 toutes les 5 min (2,5 % du VPS) | porte-sentinelle.timer, porte-sentinelle.service | Ocyan 18/12 « Oui aux deux » ; remplacée par Gatus 55-porte.yaml et Falco (coffre, sorties directes) |
| fichier d'unité ~/.config/systemd/user/prefect-worker-claude-tache.service | vps | 2e worker Prefect, hors dépôt et hors Nomad (pool claude-tache, issue #217) ; arrêté par la PR #269 | prefect-worker-claude-tache.service | oui écrit d'Ocyan 19/12 07:04Z ; remplacé par le job Nomad prefect-worker |
| ligne `"9": "l09-trace-phoenix"` de ~/empire-ia/vole/lot-1-10/pointer.sh | vps | vérification de Phoenix, retiré le 16/12 (registre 62) | aucune (unité lot-1-10-pointer déjà retirée) | oui écrit d'Ocyan 19/12 07:04Z ; Langfuse remplace Phoenix |
| ~/.local/libexec/empire-ia/eau_cause.py (dépôt : roles/eau_top/files/eau_cause.py) | vps, tour | CPU par groupe d'unités systemd sur 30 min, pointes de 5 min (etat/eau_cause_*.txt, etat/eau_pointes_*.txt) | aucune (la minuterie empire-eau-cause garde la lecture du swap) | oui écrit d'Ocyan 19/12 16:01Z (« Donc oui ») ; remplacé par cAdvisor, règle service_systemd:cpu:coeurs (#19) |
| tâches cron de Hermes `audit-doctrine-integrite` et `strangler-executeur` (en pause depuis le 17/12) | vps | contrôle de la doctrine ; retrait et remplacement des pièces maison | aucune (hermes cron remove) | oui écrit d'Ocyan 19/12 16:01Z (« je dis oui aux deux ») ; remplacées par la sonde Gatus charte-chargee, Conftest en CI et le kanban de Hermes |
| ~/empire-ia/sources/or/ai-ugc/Grace Blair Studio/daily-packs/faire-un-reel.py | vps | outil d'un jour du 13/11 (copie une commande JSON en gardant un Reel) | aucune | oui écrit d'Ocyan 19/12 16:01Z (« je dis oui a tout ») ; plus appelé, aucun remplaçant nécessaire |

Ce que porte-sentinelle faisait et qui n'a pas encore de remplaçant officiel posé (TROU) : la recherche des valeurs
des clés dans ~360 000 fichiers (son point R1 b). Remplaçant prévu : gitleaks ou TruffleHog une fois par jour, Nice 19.
`conscience.py` lit encore `conscience/porte-sentinelle.json` : il peut signaler cet état comme vieux tant qu'il n'est
pas repointé vers les sondes Gatus de la porte.

## Tâches de Hermes mises en pause (pas retirées)

- `heartbeat-ame` et `approfondissement` (tâches cron de Hermes avec modèle, toutes les 30 min et toutes les 6 h) :
  en pause le 19/12 06:47Z (`production_flux_pauses`). Leurs scripts maison `gate_heartbeat.sh` (#213) et
  `approfondissement_sujet.sh` (#214), avec leurs essais, sont RETIRÉS le 19/12 (oui d'Ocyan 07:04Z : « tu peux retirer
  Gate Heartbeat et tu peux retirer Approfondissement Sujet. En autant qu'on a leur remplaçant »), du dépôt (Git les
  garde) et de ~/.hermes/scripts du VPS. Remplaçant : Prometheus (alerte SondeGatusRouge) + Alertmanager (une alerte
  NOUVELLE, un seul groupe, 24 h entre deux relances) + la route webhook « alertes » de Hermes (rôles verite et
  hermes_config). Preuve : analyses de la route dans heartbeat.jsonl (19/12 06:31Z et 06:32Z), 0 tâche cron de Hermes
  avec modèle depuis 06:47Z.
- `chaine-reel-reparer` (tâche cron de Hermes, créée par le rôle production_flux) : en pause le 17/12 par
  `hermes cron pause`, réversible par `hermes cron resume`. Raison : Ocyan 17/12 16:21 (docs/FOCUS.md), la méthode
  actuelle des Reels est obsolète et aucun lot ne la répare ni ne la contrôle. Son remplaçant : les modules en dormance,
  une fois EN SERVICE. Réglage : `production_flux_reparer` (false = en pause).
- `audit-doctrine-integrite` (tâche cron no_agent de Hermes, toutes les 6 h) : en pause le 17/12. Cause : son script
  `~/.hermes/scripts/audit-doctrine.sh` a été retiré par le lot zéro maison (17/12 09:32 heure de Sherbrooke, commit
  e13a8006 de ~/empire-ia, archive 8e5182ef) ; la tâche échouait à chaque passage (« Script not found »). Son travail
  (vérifier que la doctrine déployée est intègre) est fait par des modules officiels : Conftest en CI
  (ci/verifs.sh, à chaque commit) et la sonde Gatus charte-chargee. Le registre (ligne 140) propose aussi
  `ansible-pull --check`. RETIRÉE le 19/12 (oui d'Ocyan 16:01Z) : `production_flux_retirees`.
- `strangler-executeur` (tâche cron de Hermes avec modèle, toutes les 4 h) : en pause le 17/12. Il retire ou remplace
  les pièces maison (migration_strangler.md), le même travail que le lot zéro maison et la session Pièces ; deux
  exécuteurs ne travaillent jamais sur la même chose. Dernier travail réel : 17/12 12:05, 1 fichier retiré
  (verif_modele_wow.py). Registre ligne 143 : « retirer ». RETIRÉE le 19/12 (oui d'Ocyan 16:01Z) : `production_flux_retirees`.
- Crochets de Hermes `~/.hermes/agent-hooks/` (jev_pre_llm.py, jev_routes.py, garde_main.py, contexte_distille.py) :
  pièces maison encore actives que l'inventaire zéro maison n'a pas vues (`amorcage/pieces_maison.py` ne lit pas ce
  dossier). Remplaçants au registre : Honcho (mémoire de Hermes), skills de Hermes (routes), Guardrails AI (ligne 335).
  Rien n'est retiré avant que chaque fonction ait son remplaçant vérifié.
