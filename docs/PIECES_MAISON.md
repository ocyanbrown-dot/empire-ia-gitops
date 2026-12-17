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
| `jev_pre_llm*` | crochet pre_llm_call de Hermes (routes vers routeur, mem0, ressources de la tour, Honcho) | Honcho + skills natives de Hermes + Guardrails AI (remplacement mené par la session Squelette ; ce lot n'y touche pas) | honcho |
| `jev_routes*` | routes importées par jev_pre_llm | Honcho + skills natives de Hermes (session Squelette ; ce lot n'y touche pas) | honcho |
| `contexte_distille*` | contexte injecté avant chaque appel du cerveau | Honcho (contexte de pair natif) | honcho |
| `garde_main*` | crochet pre_tool_call : bloque plus de 40 lignes de code écrites par le cerveau | OPA (garde-opa, déjà branché en pre_tool_call) | open |
| `garde_fait_avec_preuve*` | crochet kanban_complete : refuse un « fait » sans preuve | Évaluateurs Langfuse en ligne | valuateurs |
| `empire-garde-sortie` | plugin Hermes : garde de sortie (fin r25, CoVe, promesses) | Guardrails AI, validateur de sortie | guardrails |
| `empire-garde-timeout` | plugin Hermes : bloque les recherches sans limite | garde-fous natifs de boucle d'outils de Hermes | - |
| `empire-glm` | plugin Hermes : commande /glm vers GLM | fournisseur de modèles natif de Hermes via agentgateway | agentgateway |
| `empire-parler` | plugin Hermes : /parler et /fin vers le guichet | API Server de Hermes (port 8642) | hermes |
| `*.avant-*` | copie avant modification | aucun : l'historique git garde chaque version | - |
| `*.propose-*` | proposition de modification jamais appliquée | aucun : l'historique git garde chaque version | - |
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
| `meta_jetons*` | renouvellement des jetons Meta | jetons de page Meta sans expiration, mesurés par debug_token de Meta (module 361, rôle meta_jetons) | jetons-page-meta |
| `*renouvel*meta*` | renouvellement du jeton Meta | jetons de page Meta sans expiration, mesurés par debug_token de Meta (module 361, rôle meta_jetons) | jetons-page-meta |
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
| `*` | (à décrire : lire la pièce) | à désigner | - |

## Retraits faits par le dépôt

Pièces dont l'unité tournait et que ce dépôt a retirées (rôle modules_retires, inventory/hosts.yml). `suivi_pieces.py`
les compte comme « active » même si l'inventaire du lot zéro maison ne les a pas vues tourner : le verdict (REMPLACÉE,
RÉPOND ou TROU) vient du motif du tableau ci-dessus, jamais de cette liste.

| pièce retirée | machine | ce qu'elle faisait | unités retirées | décision |
|---|---|---|---|---|
| ~/empire-ia/scripts/evolution.py | vps | auto-amélioration (traits) | evolution-traits.timer, evolution-traits.service | ADR 0011 (17/12) |

## Unités maison arrêtées dont le script est resté

Le lot zéro maison a arrêté ces minuteurs, mais leur script est resté (statut « bloquee » : une skill de Hermes le
nomme). L'inventaire ne les comptait donc pas comme travail perdu. `suivi_pieces.py` les compte comme « active » :
le verdict vient du motif du premier tableau.

| pièce retirée | machine | ce qu'elle faisait | unités retirées | décision |
|---|---|---|---|---|
| ~/empire-ia/scripts/meta_jetons.py | vps | renouvelait le jeton Meta et les jetons de page (le 1er et le 21, vérification quotidienne) | meta-renouvellement.timer, jeton-meta-renouveler.timer | lot zéro maison (Ocyan 17/12 14:01) |

## Verdicts posés avec leur raison

Pièces qui ne doivent pas être remplacées, avec la raison écrite. Le verdict compte seulement si la preuve (fichier de
~/empire-ia/etat/) existe, ou si la colonne preuve vaut « - » parce que la raison est la phrase datée d'Ocyan.

| motif (glob) | verdict | pourquoi | preuve |
|---|---|---|---|
| `publier_approuves*` | OBSOLÈTE | chaîne Reel actuelle (du OUI à la publication) ; Ocyan 17/12 16:21 : « le procéder d'en ce moment pour les reels est obsolète » | - |
| `productions*` | OBSOLÈTE | suivi des productions de la chaîne Reel actuelle ; Ocyan 17/12 16:21 | - |
| `chaine_vente_wow*` | OBSOLÈTE | chaîne de vente des Reels actuels ; Ocyan 17/12 16:21 | - |
| `notif_production*` | OBSOLÈTE | avis de production de la chaîne Reel actuelle ; Ocyan 17/12 16:21 | - |
| `sync_publie_graph*` | OBSOLÈTE | synchronisation de PUBLIE.csv, registre de la chaîne Reel actuelle ; Ocyan 17/12 16:21 | - |
| `stories_du_jour*` | OBSOLÈTE | stories de la chaîne de production actuelle, même procédé que les Reels ; Ocyan 17/12 16:21 (étiquette, rien supprimé) | - |
| `etat_argent*` | OBSOLÈTE | relevé des ventes attachées aux Reels actuels ; Ocyan 17/12 16:21 | - |
| `empire-reprise-jeudi*` | SANS OBJET | tâche ponctuelle du lot 8b (retour du quota jeudi 07:00), faite | hermes_retour_7h.txt |
