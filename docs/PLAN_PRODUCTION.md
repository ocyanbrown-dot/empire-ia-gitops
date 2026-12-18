# Plan de production des Reels (Grace, Nicole)

Version du 17/12/2026, lot 10d. Copié par GitOps dans `~/empire-ia/etat/plan_production.md` à chaque lot.
**Hermes, chaque agent et chaque lot lisent ce fichier d'abord**, surtout après une compression de contexte.
Source détaillée des modules : `audit-production/inventaire_modules_production.md` (158 modules, 24 écartés en 17 b).

## 1. Pourquoi la production est nulle aujourd'hui (cause racine)

Les modules existent, mais **rien ne les appelle dans l'ordre**. Il manquait le chef d'orchestre : un programme qui lance
chaque étape, passe le résultat à la suivante, prouve que chaque étape a tourné, et qu'une personne surveille pour réparer.
- Le chef d'orchestre (le squelette) : **Prefect** (PrefectHQ/prefect ★24 341), flux « reel », une tâche par appel de module.
- La personne qui le lance et répare : **Hermes** (NousResearch/hermes-agent ★273 752), par son cron et son kanban.
- Les preuves : **Gatus** (TwiN/gatus ★13 161), une sonde par étape, verte seulement si l'étape a tourné aujourd'hui.

## 2. Qui lance quoi, quand (personne n'attend Ocyan ni Claude)

| Quand (heure de Sherbrooke) | Qui | Quoi |
|---|---|---|
| Chaque jour 05:30 | Hermes, tâche cron `chaine-reel-lancer` (script, **sans modèle**) | Lance le flux Prefect « reel » sur les deux comptes |
| Toutes les 30 min | Hermes, tâche cron `chaine-reel-reparer` (le script de surveillance tourne ; le modèle ne se réveille **que si l'état change**) | Lit `etat/flux_reel/dernier.json`, trouve la cause racine de chaque étape branchée rouge, ouvre une tâche kanban « réparer reel-NN », répare lui-même sauf root, dépense, suppression ou envoi public, relance la chaîne |
| Pendant le flux | Pool Prefect `eau` : workers vps-1 (file vps) et tour-1 (file tour), puis portables | Reçoivent les étapes placées sur eux (règle « eau ») |
| À chaque rendu | `controle_visages.py` (MediaPipe) | Refuse un rendu dont le texte touche un visage |
| 11:00, 14:00, 17:00 | Publication (lot 22), seulement les Reels avec le OUI d'Ocyan | Décision du coordinateur, Ocyan peut changer |
| Après chaque lot GitOps | Ocyan colle le bloc ; Claude lit le résumé | Rien ne s'applique tout seul (pause du 17/12 01:25) |

## 3. Squelette et muscles (jamais de manque de quota)

Règle d'Ocyan (17/12 01:53) : « si tous les appels sont transformé en squelette (code et scripts) et que les llm ne
deviennent que les muscles a des moments clées, on aura plus jamais de manque de quota ».
- Le modèle n'est appelé qu'à **3 endroits** de la chaîne : adapter le texte de la virale (étape 3), le juge (étape 9),
  le message DM qu'Eversell envoie pour un mot (lot 14). Tout le reste est du code.
- Chaque muscle est une tâche Prefect avec `cache_policy=INPUTS` : mêmes entrées, même résultat, **sans rappeler le modèle**.
- **Langfuse** (langfuse/langfuse ★38 745) trace chaque appel ; `appels_repetes.py` liste chaque jour les appels vus 2 fois
  ou plus (Langfuse + empreinte de la porte) : chacun devient du code.
- **DSPy + GEPA** (stanfordnlp/dspy ★39 562, gepa-ai/gepa ★7 878) compilent ces 3 consignes une fois le juge vert (lot 21).
- Hermes lui-même : son lancement quotidien est un script sans modèle ; sa surveillance ne réveille le modèle qu'au changement.

## 4. Une seule réserve de calcul (règle « eau »)

Ocyan 17/12 02:01 : « unifier toutes les ressources… le portable, la tour, le vps, les portables, le cloud claude, RUNPOD +
ComfyUI ». Chaque étape va à la machine la **moins chargée en % de sa capacité** (charge lue sur node_exporter,
prometheus/node_exporter ★14 053). Une ressource payante passe après toutes les gratuites.

**Lot « eau » (17/12, Ocyan 13:22 « donc l'eau en priorité »)** : un seul pool Prefect `eau` ; chaque machine y a sa file
à son nom (`vps`, `tour`, puis `portable`) et toutes écoutent la file `commun`. Le travail sans machine imposée part au
premier worker qui a une place, donc en proportion de sa limite (VPS 1, tour 4, portables 2). Nomad en mode spread.
Preuve toutes les 2 min (rôle `eau`) : `etat/eau.txt` (% de CPU de chaque machine, node_exporter), sondes Gatus
`eau-vps-sous-25` (VPS sous 25 % de CPU) et `eau-ecart` (rouge si l'écart entre machines dépasse 30 points, valeur de
départ ajustable, après 3 passages de suite). La cause de la charge du VPS est relevée par le bloc dans `etat/eau_cause.txt` :
ce qui tourne hors GitOps (minuteries maison, conteneur G0DM0D3 non inscrit) ne bouge que sur le oui d'Ocyan, ligne par ligne.

| Ressource | Comment elle entre dans la réserve | Sait faire | État 17/12 |
|---|---|---|---|
| VPS (srv1928513) | worker Prefect `vps-1`, limite 1, pool `eau`, file `vps` | appels aux services en ligne, petits calculs | worker en ligne (sonde prefect-worker-vps) |
| Tour (GTX 1050) | worker Prefect `tour-1`, limite 4, pool `eau`, file `tour`, serveur Prefect | rendus, ffmpeg, GPU si sa mémoire suffit | joignable (lot 10b : ssh code 0) ; mémoire GPU lue par le flux |
| Portable Windows d'Ocyan | worker Prefect (lot 10e), sur secteur seulement | calcul | pas encore de worker |
| Portables du père (Ubuntu) | worker Prefect, quand Ocyan dit go | calcul | pas installés |
| Claude (Claude Code, `claude -p`) | les 3 muscles | texte, juge, DM | revenu à 07:00 le 17/12 |
| RunPod + ComfyUI | runpod-workers/worker-comfyui ★751 (point d'accès serverless officiel), flux Tensor Labs (SCAIL, GOD, Krea 2 LoRA), inventaire_comfyui.py | GPU à la seconde | **dépense** : compte et chaque lot = OK d'Ocyan, coût estimé affiché avant ; pas de compte |

Étapes GPU (ProPainter sczhou ★7 168, SAM 2 facebookresearch ★20 373, MatAnyone 2 pq-yang ★971) : sur la tour **seulement
si un vrai essai** y a tourné sans manque de mémoire (`etat/flux_reel/gpu_essais.json`, lot 19), sinon RunPod après l'OK.
Aucun seuil de mémoire inventé.

## 4 bis. Hermes superviseur (après la preuve de l'eau, Ocyan 18/12 18:01 « comment hermes peut tout superviser lui-même? »)

Pas avant que l'eau (Nomad par défaut) soit EN SERVICE ; un seul module à la fois. Modules officiels seulement :
1. Alertmanager (prometheus/alertmanager) envoie chaque alerte (Gatus, Prometheus, Falco) par webhook à la boîte d'Hermes
   (Hermes API server, port 8642), en plus de ntfy.
2. Accès natif d'Hermes à Nomad, Prefect, Prometheus/Alertmanager, Gatus et Langfuse : MCP officiel de chaque module, ou
   passerelle officielle API vers MCP là où il n'en existe pas.
3. La réparation simple est faite par les modules eux-mêmes : check_restart de Nomad, Nomad Autoscaler avec de vraies
   politiques, retries de Prefect. Hermes ne traite que ce qu'ils ne couvrent pas.
4. Hermes rapporte à Ocyan par ntfy.

Preuve EN SERVICE : une panne provoquée exprès, vue, traitée et rapportée par Hermes sans intervention, avec l'heure.

## 5. La chaîne d'un Reel (10 étapes, ordre de fabrication)

| # | Étape | Modules (officiels) | Où | Sonde Gatus | Lot qui la branche | État 17/12 |
|---|---|---|---|---|---|---|
| 1 | Chasse : copier une vraie virale (2 de portée pour 1 de vente) | yt-dlp, Instaloader, lecture IG par Chrome CDP | cpu | reel-01-chasse | 12 | pas branchée |
| 2 | Dissection : plans, texte mot pour mot, police, son, temps forts, pourquoi | FFmpeg, faster-whisper, PaddleOCR, librosa, grilles Kallaway | cpu | reel-02-dissection | 18 | pas branchée |
| 3 | Texte de la virale adapté (muscle 1) | Claude Code + cache Prefect | llm | reel-03-texte | 13 | pas branchée |
| 4 | Effacer le texte incrusté | LaMa, ProPainter | gpu | reel-04-effacement | 19 | pas branchée |
| 5 | Détourer (MatAnyone 2 + SAM 2, **jamais RVM**) | SAM 2, MatAnyone 2 | gpu | reel-05-detourage | 19 | pas branchée |
| 6 | Génération Genjutsu 480p 9:16 | Higgsfield Genjutsu, plafond de dépense dans la tâche Prefect | saas | reel-06-generation | 11 | pas branchée |
| 7 | Incrustation : miroir, texte comme dans Edits, son de la virale, **texte centré hors visages** | Remotion (remotion-dev ★79 966), MediaPipe (google-ai-edge ★38 203), FFmpeg hflip | cpu | reel-07-incrustation + reel-texte-hors-visages | 13 | pas branchée ; contrôle des visages posé (10d) |
| 8 | Finition : revue d'images, look 9, -14 LUFS, 1080x1920 | FFmpeg loudnorm, VMAF | cpu | reel-08-finition | 20 | pas branchée |
| 9 | Juge calibré sur les verdicts d'Ocyan (muscle 2) | juge_reel.py + juge_fiabilite.py, Langfuse, DSPy + GEPA | llm | reel-09-juge | 21 | compteur : 6 NON lus sur 10 requis |
| 10 | Livraison : ready/, mot-clé Eversell, lien LinkTwin, produit, publication après le OUI | Eversell (seul répondeur DM), LinkTwin, API Graph | saas | reel-10-livraison | 14 | pas branchée |

Bout en bout : sonde `reel-bout-en-bout`, verte seulement quand un Reel est sorti de l'étape 10.

## 6. Règles de la chaîne (paroles d'Ocyan)

- **Copier une virale, la disséquer, la refaire en mieux** (17/12 01:22) : jamais de texte inventé, jamais nos vieux clips recyclés.
- **Comprendre pourquoi** chaque élément marche (17/12 01:22) : la fiche de dissection le dit avant le rendu.
- **Texte jamais sur un visage** (17/12 02:05, NON du Reel Grace 16/12 REEL_2) : « DU TEXTE DOIT TOUJOURS ÊTRE CENTRÉ ET
  LAISSER LE VIEWER VOIR L'EXPRESSION FACIALE DES ACTEURS ». `controle_visages.py zones` donne la bande centrée libre à
  Remotion ; `controle_visages.py controle` refuse le rendu si le texte couvre un visage.
- **Rien de maison** (17/12 01:23 et 02:05) : notre code n'est que de la colle entre modules officiels. Les outils maison
  du PC ne reviennent pas : garde de coût = garde GLM existante + limites agentgateway (agentgateway/agentgateway ★6 889)
  + plafond de dépense dans la tâche Prefect avant chaque appel Higgsfield ou RunPod ; registre des publications =
  NocoDB (nocodb/nocodb ★65 748) + sync_publie_graph.py.
- **Dépense = OK d'Ocyan par lot** : crédits Higgsfield, RunPod, Ghost. Coût estimé affiché avant.
- **Eversell seul répondeur DM** : repondeur_mots_cles.py n'envoie plus, reste installé.
- **Fichiers du studio en contradiction avec ses décisions** (à corriger dans les fichiers actifs du PC, dossier
  ZONES\Instagram, au lot 10e ; la copie du VPS dans `sources/or/ai-ugc` est marquée « DÉPLACÉ, ne plus écrire ici ») :
  ce plan prime sur eux. Détourage = MatAnyone 2 + SAM 2, **jamais RVM** (chaine.py, DETOURAGE.md disent encore RVM).
  **Pas de limite « 1 Trial par jour »** (revenue le 2 déc). **Jamais « follow me first »** dans un DM. **Look 9 remplace
  realisme.py** : la recette réalisme n'est plus obligatoire (CHECKLISTS le dit encore).
- **Jamais de suppression comme réparation** (16/12 18:45) : cause racine d'abord.

## 7. Ordre de mise en service (ce qui a vendu en octobre d'abord)

| Lot | Contenu |
|---|---|
| 10d | Flux « reel », réserve de calcul, Hermes lance et répare, sondes par étape, contrôle des visages, appels répétés, ce plan |
| 10e | Worker Prefect du portable ; corrections des fichiers du studio sur le PC (RVM, 1 Trial par jour, « follow me first », recette réalisme) |
| 11 | Genjutsu avec plafond de dépense, solde Higgsfield lu, OK d'Ocyan par lot |
| 12 | Chasse : copier les virales (2 de portée pour 1 de vente), variantes Trial |
| 13 | Texte comme dans Edits : Remotion sur la tour, polices d'Edits, miroir, DA Grace, son de la virale, texte adapté par Claude, hors visages |
| 14 | Mot-clé Eversell vérifié, LinkTwin, produit par Reel |
| 15 | Stories et profil en entonnoir |
| 16 | Ventes lues chaque matin, par vidéo |
| 17 | Rendu E5 et Nicole s'ils sont encore rouges |
| 18 | Dissection |
| 19 | Effacement et détourage (tour ou RunPod) |
| 20 | Finition |
| 21 | Juge calibré, puis DSPy + GEPA |
| 22 | Publication à 11:00, 14:00, 17:00 |
| 23 | Alertes ntfy et preuve de bout en bout |

## 8. Les 3 blocages durs (17/12)

1. **Nom « tour » depuis le VPS** : alias SSH du VPS ; le lot 10b a prouvé `ssh tour` code 0. Le bloc 10d imprime
   `ssh -G tour` (nom réel) et refait l'essai.
2. **Mémoire de la GTX 1050** pour SAM 2 et MatAnyone 2 : lue par l'étape `mesure_gpu` sur le worker de la tour
   (nvidia-smi) ; « suffit » seulement après un vrai essai (lot 19), sinon RunPod après l'OK d'Ocyan.
3. **Qui écrit le texte jusqu'à lundi** (Ghost vide jusqu'au lundi 21/12 06:00) : Claude est revenu à 07:00 le 17/12 et
   fait le muscle texte de la chaîne. Le choix de passer par Ghost X1 (payant) reste à Ocyan.

## 9. Ce qui reste à Ocyan (personne ne peut le faire à sa place)

Clics OAuth (OneDrive rclone, appli TikTok), verdicts OUI/NON des Reels, OK par lot de génération (Higgsfield, RunPod),
identifiants de suivi Amazon, clé API LinkTwin, « Go live » d'Eversell, sudo du lot root.

## 10. Écartés (ne reviennent jamais)

Les 24 outils de la section 17 b de l'inventaire, dont : Kling et Wan (« le seul modèle puissant et réaliste c'est
genjutsu »), RVM, rembg, color-matcher, iphone_look.py, ManyChat, OpenArt, delogo et flou, Seedance video edit,
compte à rebours en story, shuffle, « Link in my bio », LiteLLM, rea-unlimited (archives de refus).
