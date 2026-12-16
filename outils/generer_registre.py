import re,sys
src=open('/mnt/project-files/audit-modules/registre_conversation_15-12.md').read()
rows=[l for l in src.splitlines() if re.match(r'^\| \d+ \|',l)]
maj={
 '77':('À VÉRIFIER (lot 2) : ce que la tâche cron appelle vraiment ; Ocyan a résilié ChatGPT, la raison « quota Codex » est retirée 23:45','23:45'),
 '23':('ROUGE (connexion refusée depuis le redémarrage de l\'étape 6, 22:00 ; ancienne config remise)','22:04'),
 '57':('RETIRÉ (décision Ocyan 21:24 ; 40/40 souvenirs dans Honcho ; sauvegarde ~/sauvegardes/mem0-20261215-1645 ; mem0-memoire.service arrêté)','21:49'),
 '66':('RETRAIT EN COURS (décision 21:21) : tunnel tour-ollama arrêté ; le conteneur honcho-ollama de la tour tourne encore, il sert les embeddings nomic de Honcho et a chargé qwen','22:04'),
 '96':('RETRAIT EN COURS : 4 programmes appellent encore qwen (routeur_modeles, crochet_fond, contradicteur, banc_refus) ; étape 7 les passe sur GLM','22:04'),
 '88':('Mem0 RETIRÉ (21:24) ; Hindsight, OpenRouter, Portkey REJETÉS « pour l\'instant »','21:24'),
 '92':('RETRAIT EN COURS : étape 7c repointe le nom gratuit-gemini vers GLM, Gemini sort de LiteLLM','22:40'),
 '48':('EN COURS (ce fichier, dans le dépôt)','22:10'),
 '16':('EN COURS 23:12 : oui d\'Ocyan « mode appliquer sur le VPS et la tour » ; le lot 1 fait un contrôle à blanc puis applique, sans les plays sudo (tag root) ; preuve etat/lot1_gitops.txt','23:12'),
 '57b':None,
}
out=[]
for l in rows:
    c=[x.strip() for x in l.strip('|').split('|')]
    if c[0] in maj and maj[c[0]]:
        c[5],c[6]=maj[c[0]]
    out.append(c)
nouveaux=[
 ['Renovate (application GitHub Mend Renovate)','renovatebot/renovate (★23 518)','met à jour toutes les versions figées du dépôt par pull request','GitHub','DÉCIDÉ (attend ton clic OAuth sur l\'application)','21:28'],
 ['unattended-upgrades','paquet Debian/Ubuntu (★369 sur le miroir GitHub)','correctifs de sécurité du système','VPS, tour','DÉCIDÉ','21:28'],
 ['ansible-core 2.21.7 (venv officiel pip)','ansible/ansible (★71 745)','moteur du GitOps','VPS','EN SERVICE (contrôle à blanc code 0)','22:00'],
 ['Collection community.general 12.6.8 (git_config)','ansible-collections/community.general','filtre Git de Hermes en module officiel','VPS','EN SERVICE (installée)','22:00'],
 ['Rôle modules_retires (arrêt et désactivation déclarés)','ansible/ansible','garde éteint ce qui est retiré','VPS, tour','DÉCIDÉ (dans le dépôt, mode vérifier)','21:40'],
 ['Cache exact LiteLLM (Redis, conteneur redis-cache)','BerriAI/litellm (★65 091), redis','2e appel identique = 0 appel au modèle','VPS 127.0.0.1:6379','EN SERVICE pour 3 classes seulement (traduction, classement, vérification)','22:00'],
 ['Détection des appels répétés dans Langfuse','langfuse/langfuse (★38 655)','repérer tout appel vu 2 fois','VPS','DÉCIDÉ','22:10'],
 ['Skills natives de Hermes (SKILL.md, revue tous les 10 tours)','NousResearch/hermes-agent (★272 949)','un travail répété devient une skill avec ses scripts','VPS','À PROUVER (fonction documentée, usage chez toi pas mesuré)','22:10'],
 ['Cache des tâches Prefect (cache_policy) + flows en DAG','PrefectHQ/prefect (★24 332)','le squelette tourne en DAG, même entrée = pas recalculé','VPS, tour','DÉCIDÉ','22:10'],
 ['Compilateurs de traces en code (etchplan, determinize, autocompile)','Egoist-Machines/etchplan (★32), iamdgarcia/determinize (★0), mirkokiefer/autocompile (★6)','appel répété transformé en code tout seul','aucun','REJETÉ (pas officiels, trop petits)','22:10'],
 ['Sondes fonctionnelles Gatus (conditions sur le corps de la réponse)','TwiN/gatus (★13 144)','« en service » = fait son travail, pas juste vivant','VPS','DÉCIDÉ (une par module du registre)','22:10'],
 ['systemd Restart=on-failure (self-healing)','systemd','relance seule un module qui tombe','VPS, tour','DÉCIDÉ (fichier d\'appoint par module, mode appliquer)','22:10'],
 ['Backstage, catalogue de logiciels','backstage/backstage (★35 055)','unit tous les modules (API, MCP, GraphQL, gRPC, AsyncAPI) dans un catalogue','tour','DÉCIDÉ (après Nomad)','22:10'],
 ['Consul, registre de services + contrôles de santé','hashicorp/consul (★30 154)','chaque service vivant s\'inscrit et se fait vérifier','tous','REJETÉ 22:11 (la découverte native de Nomad, avec contrôles de santé, suffit pour 3 machines ; seulement si un maillage de services devient nécessaire)','22:15'],
 ['osquery, découverte sur chaque machine','osquery/osquery (★23 879)','déniche processus, ports, unités, conteneurs, paquets, crontab','VPS, tour, portable','DÉCIDÉ','22:10'],
 ['Syft, inventaire des bibliothèques (SBOM)','anchore/syft (★10 068)','déniche chaque SDK et bibliothèque','aucun','REJETÉ 22:15 (Trivy fait la même chose et vérifie aussi les failles)','22:15'],
 ['Trivy, inventaire des bibliothèques (SBOM) + failles connues','aquasecurity/trivy (★40 269)','déniche chaque SDK et bibliothèque dans les venvs et conteneurs','VPS, tour','DÉCIDÉ','22:15'],
 ['Découverte de services native de Nomad (provider nomad, contrôles de santé)','hashicorp/nomad (★17 170)','chaque service lancé par Nomad s\'inscrit et se fait vérifier','tour, VPS, portable','DÉCIDÉ (avec Nomad)','22:15'],
 ['Nomad check + check_restart (sonde de vie qui teste la vraie réponse, relance auto)','hashicorp/nomad (★17 170)','empêche un module de rester sans répondre : Nomad le relance seul','tour, VPS, portable','DÉCIDÉ 22:15 (LiteLLM est le premier module à passer sous Nomad, après l\'étape 7a)','22:15'],
 ['systemd WatchdogSec (sd_notify)','systemd','relance un module figé qui ne signale plus qu\'il vit','VPS, tour','DÉCIDÉ 22:15 (seulement pour les modules qui parlent sd_notify)','22:15'],
 ['Alias de modèles LiteLLM = point unique de bascule de moteur','BerriAI/litellm (★65 091)','chaque programme appelle un nom (alias) ; changer le moteur = changer la cible de l\'alias à un seul endroit','VPS','DÉCIDÉ 22:19 (aujourd\'hui des programmes appellent encore des moteurs en direct)','22:19'],
 ['Appels LLM texte de Honcho (deriver, dialectic) via un alias LiteLLM','plastic-labs/honcho + BerriAI/litellm','Honcho suit la bascule Claude / GLM comme le reste','tour, VPS','DÉCIDÉ 22:19 (aujourd\'hui : Claude haiku par la route /claude de la porte)','22:19'],
 ['Embeddings de Honcho sur nomic-embed-text','ollama/ollama','vecteurs de la mémoire ; changer de modèle = recalculer tous les vecteurs','tour (conteneur honcho-ollama)','EN SERVICE (gardés sauf décision contraire d\'Ocyan)','22:19'],
 ['Rappel garde_glm (callback LiteLLM)','maison dans BerriAI/litellm','plafond et garde des appels GLM','VPS','ROUGE avec LiteLLM','22:04'],
 ['Dependabot','dependabot (GitHub)','mises à jour des dépendances','GitHub','REJETÉ 21:28 (Renovate couvre tous les types de fichiers)','21:28'],
 ['Fleet','fleetdm/fleet (★7 373)','pilote osquery sur beaucoup de machines','aucun','REJETÉ 22:15 (inutile pour 3 machines)','22:15'],
 ['Docker Engine','moby/moby','fait tourner les conteneurs (Honcho, Redis, Langfuse, Open WebUI)','VPS, tour','EN SERVICE','22:04'],
 ['Plugin Hermes empire-glm','maison (plugin Hermes)','branche Hermes sur GLM','VPS','EN SERVICE (activé dans config.yaml)','22:06'],
 ['Plugin Hermes langfuse','NousResearch/hermes-agent','traces de Hermes vers Langfuse','VPS','EN SERVICE (activé)','22:06'],
 ['Plugin Hermes google','NousResearch/hermes-agent','outils Google','VPS','NON DISCUTÉ (activé)','22:06'],
 ['Plugin Hermes hermes-mobile-app-connector','NousResearch/hermes-agent','appli mobile de Hermes','VPS','NON DISCUTÉ (activé)','22:06'],
 ['Plugins Hermes qqbot et weixin','NousResearch/hermes-agent','messageries chinoises','VPS','NON DISCUTÉ (activés, sans usage connu : à trancher)','22:06'],
 ['Plugin Hermes empire-parler','maison (plugin Hermes)','parole','VPS','PAUSE (désactivé dans config.yaml)','22:06'],
 ['Plugin Hermes empire-garde-sortie (GARDE r25)','maison (plugin Hermes)','garde la sortie de Hermes','VPS','EN SERVICE (activé)','22:06'],
 ['Crochets jev_pre_llm.py + jev_routes.py','maison (crochets Hermes)','contexte avant chaque appel (mémoire, routes, Honcho)','VPS','EN SERVICE ; appelle encore Mem0 (ligne 287) : étape 7','22:04'],
 ['routeur_modeles.py (cran « libre » qwen)','maison','choisit le modèle par classe d\'appel','VPS','ROUGE pour le cran libre (tunnel 11434 coupé) : étape 7 vers GLM','22:04'],
 ['crochet_fond.py (STORM, GraphRAG, contradicteur)','maison','travail de fond du crochet','VPS, tour','EN SERVICE ; STORM et contradicteur appellent qwen : étape 7','22:04'],
 ['contradicteur.py + banc_refus.py','maison','objections, banc de refus','VPS','ROUGE probable (qwen local) : étape 7','22:04'],
 ['pointer.sh / point_prod.sh (lots 1-10, 21-30)','maison autour de Gatus','pointent les sondes production','VPS','EN SERVICE ; listes encore l02 et l24 : étape 7','22:04'],
 ['coeur-veille','maison','veille du système','VPS','NON MESURÉ (composant du squelette)','21:20'],
 ['gate_heartbeat.sh + filtre wakeAgent','maison','réveil de l\'agent seulement quand utile','VPS','EN SERVICE (preuve 11/11)','21:20'],
 ['heartbeat-ame','maison','battement de l\'âme','VPS','ROUGE (battement absent depuis 40 min)','22:04'],
 ['audit-doctrine','maison','audit de la doctrine','VPS','NON MESURÉ (composant du squelette)','21:20'],
 ['SOUL.md règles 31 à 33','maison (Hermes)','doctrine de Hermes','VPS','EN SERVICE (fichier lu par Hermes)','21:20'],
 ['socle/SOCLE.md + skill doctrine-quota','maison (skill Hermes)','règles de quota','VPS','EN SERVICE (fichier)','21:20'],
 ['strangler-executeur','maison','remplace l\'ancien code petit à petit','VPS','ROUGE (battement absent depuis 5 h)','22:04'],
 ['cerveau_entite','maison','cerveau de l\'entité','VPS','NON MESURÉ (composant du squelette)','21:20'],
 ['GARDE CoVe','maison','vérification en chaîne des réponses','VPS','NON MESURÉ (composant du squelette)','21:20'],
 ['claude-tache, claude-empire','maison','lancent des tâches Claude','VPS','NON MESURÉ (composant du squelette)','21:20'],
 ['bureau.ps1','maison','pilote le portable Windows','portable','EN SERVICE (sonde l44 verte)','21:20'],
 ['verifier-live','maison (outil du connecteur)','état des sondes pour Claude','VPS','EN SERVICE (lu à 22:04)','22:04'],
 ['budget_glm.json + passation_quota.md','maison','budget GLM et passation de quota','VPS','EN SERVICE (bascule ACTIVE niveau 100)','22:04'],
 ['suite-chemin-critique.service + chemin_critique.md','maison','ordre des étapes du chemin critique','VPS','EN SERVICE ; chemin_critique.md pas à jour depuis 04:32 ET','21:20'],
 ['minuteurs battants (bascule-passation, branchements-sonde, canal-approuver, wow-service-client)','maison (systemd timers)','tâches planifiées avec battement Gatus','VPS','ROUGE (4 battements absents)','22:04'],
 ['CNCF Landscape','cncf/landscape (★10 049)','carte officielle des outils cloud par catégorie, pour trouver le module le plus qualifié','aucun (site de référence)','DÉCIDÉ 22:30 (outil de choix)','22:30'],
 ['OSS Insight','pingcap/ossinsight (★2 544)','compare les dépôts : étoiles, activité, contributeurs','aucun (site de référence)','DÉCIDÉ 22:30 (outil de choix)','22:30'],
 ['OpenSSF Scorecard','ossf/scorecard (★5 926)','note la santé et la sécurité d\'un dépôt avant de l\'adopter','GitHub Actions du dépôt','DÉCIDÉ 22:30','22:30'],
 ['Plugin Tech Radar de Backstage','backstage/community-plugins (★433)','montre pour chaque module : adopter, essayer, évaluer, retirer','tour (avec Backstage)','DÉCIDÉ 22:30 (après Backstage)','22:30'],
 ['Build Your Own Radar','thoughtworks/build-your-own-radar (★2 601)','radar des technologies à partir d\'un fichier','tour','PROPOSÉ 22:30 (le plugin Backstage fait la même chose dans le catalogue)','22:30'],
 ['Dates de revue des ADR','npryce/adr-tools (★5 806)','chaque décision porte une date de revue pour être revérifiée','VPS','DÉCIDÉ 22:30','22:30'],
 ['Conftest (règles OPA appliquées au dépôt)','open-policy-agent/conftest (★3 319)','chasse au fait maison : la CI refuse tout composant absent du registre ou marqué REJETÉ','GitHub Actions','PROPOSÉ 22:40 (1re pièce de la chasse au fait maison)','22:40'],
 ['Règles Semgrep « fait maison »','semgrep/semgrep (★18 348)','chasse au fait maison : repère dans le code les copies maison de fonctions qu\'un module officiel fait déjà (proxy, liste d\'appelants, file d\'attente)','GitHub Actions','PROPOSÉ 22:40 (Semgrep déjà au registre, ligne 53 ; ici ses règles dédiées)','22:40'],
 ['Renovate replacement rules (replacementName)','renovatebot/renovate (★23 518)','chasse au fait maison : remplace un paquet abandonné ou maison par son successeur officiel, par pull request','GitHub','PROPOSÉ 22:40 (dépend de Renovate, attend ton clic OAuth)','22:40'],
 ['OpenRewrite','openrewrite/rewrite (★4 039)','réécriture automatique de code (migrations)','aucun','REJETÉ 22:40 pour Python (fait pour Java ; rewrite-python ★33 trop jeune) ; gardé comme référence','22:40'],
 ['LibCST (codemods Python)','Instagram/LibCST (★1 979)','réécriture automatique du code Python maison vers l\'appel du module officiel','GitHub Actions','PROPOSÉ 22:40 (équivalent Python d\'OpenRewrite)','22:40'],
 ['LiteLLM virtual keys (clés par appelant)','BerriAI/litellm (★65 091)','identité, budget et modèles permis par appelant : candidat officiel pour remplacer la liste d\'appelants maison de la porte','VPS','PROPOSÉ 22:40 (1er cas de la chasse au fait maison ; touche ta porte, attend ton oui)','22:40'],
 ['Bifrost (passerelle LLM)','maximhq/bifrost (★10 458)','passerelle LLM','aucun','À L\'ÉTUDE 22:40 (candidat face à LiteLLM + porte)','22:40'],
 ['Portkey AI Gateway','Portkey-AI/gateway (★13 517)','passerelle LLM','aucun','À L\'ÉTUDE 22:40 (était REJETÉ « pour l\'instant » à 04:24)','22:40'],
 ['Agent Router (ex Envoy AI Gateway)','theagentrouter/agent-router (★2 526, bâti sur Envoy Gateway)','passerelle LLM sur Envoy','aucun','À L\'ÉTUDE 22:46 (dépôt confirmé)','22:46'],
 ['TensorZero','tensorzero/tensorzero (★11 704)','passerelle LLM + optimisation','aucun','À L\'ÉTUDE 22:40 (dernier envoi juin 2026)','22:40'],
 ['Kong AI Gateway','Kong/kong (★44 492)','passerelle API avec greffons IA','aucun','À L\'ÉTUDE 22:40','22:40'],
 ['agentgateway','agentgateway/agentgateway (★6 846)','passerelle LLM et agents (MCP, A2A) : une cible active par nom, bascule par une ligne Git, aucun repli','VPS','PROPOSÉ 22:46 (proposition prête : audit-modules/agentgateway ; mode vérifier après 7c ; rien sur le VPS sans ton oui)','22:46'],
 ['new-api','QuantumNous/new-api (★53 561)','passerelle LLM','aucun','À L\'ÉTUDE 22:46','22:46'],
 ['claude-code-router','musistudio/claude-code-router (★38 606)','aiguille Claude Code vers d\'autres moteurs','aucun','À L\'ÉTUDE 22:46','22:46'],
 ['Higress','higress-group/higress (★9 969)','passerelle IA sur Envoy','aucun','À L\'ÉTUDE 22:46','22:46'],
 ['MoneyPrinterTurbo (« Montage MPT »)','harry0703/MoneyPrinterTurbo (★149 292)','montage vidéo automatique','VPS (vole + venv mpt)','NON MESURÉ 22:46 (cloné, usage à confirmer)','22:46'],
 ['Voyager','MineDojo/Voyager (★7 376, dernier envoi avril 2024)','agent qui apprend des compétences','VPS (vole)','NON MESURÉ 22:46 (cloné, plus suivi depuis 2024)','22:46'],
 ['Postiz (version postiz-cheap)','SamurAIGPT/postiz-cheap (★1 461), fourche de gitroomhq/postiz-app (★43 841)','programmation des publications réseaux sociaux','VPS (vole)','NON MESURÉ 22:46 (la fourche installée, pas l\'original)','22:46'],
 ['shopify-mcp','GeLi2001/shopify-mcp (★253)','boutique Shopify pour Hermes','VPS (vole + shopify-mcp-hermes.sh)','NON MESURÉ 22:46','22:46'],
 ['DSers MCP','dsers/dsers-mcp-server (★23)','dropshipping DSers pour Hermes','VPS (vole)','NON MESURÉ 22:46','22:46'],
 ['Instaloader','instaloader/instaloader (★14 131)','téléchargement Instagram','VPS (vole + venv)','NON MESURÉ 22:46','22:46'],
 ['instagram-account-mcp','joinhackyard/instagram-account-mcp (★2)','compte Instagram pour Hermes','VPS (vole)','NON MESURÉ 22:46 (★2 : très jeune)','22:46'],
 ['librosa','librosa/librosa (★10 126)','analyse audio (rythme des montages)','VPS (vole + 2 venvs)','NON MESURÉ 22:46','22:46'],
 ['auto-subtitle','m1guelpf/auto-subtitle (★2 302, dernier envoi juillet 2024)','sous-titres automatiques','VPS (vole + venv autosub)','NON MESURÉ 22:46 (plus suivi depuis 2024)','22:46'],
 ['ProactiveAgent','thunlp/ProactiveAgent (★702)','agent qui prend l\'initiative','VPS (vole)','NON MESURÉ 22:46','22:46'],
 ['analytix','parafoxia/analytix (★45)','statistiques YouTube','VPS (vole)','NON MESURÉ 22:46','22:46'],
 ['GPT Researcher','assafelovic/gpt-researcher (★31 189)','recherche web automatique','VPS (vole)','NON MESURÉ 22:46','22:46'],
 ['browser-use','browser-use/browser-use (★123 604)','pilotage de navigateur par un agent','VPS (venv browseruse)','NON MESURÉ 22:46','22:46'],
 ['Guardrails AI','guardrails-ai/guardrails (★7 693)','validation des sorties LLM','VPS (venv guardrails)','NON MESURÉ 22:46','22:46'],
 ['MediaPipe','google-ai-edge/mediapipe (★38 179)','vision (visages, poses)','VPS (venv mediapipe)','NON MESURÉ 22:46','22:46'],
 ['Hermes self-evolution','NousResearch/hermes-agent-self-evolution (★5 965, à confirmer : venv self-evolution)','Hermes améliore ses propres compétences','VPS (venv)','NON MESURÉ 22:46','22:46'],
 ['CUE','cue-lang/cue (★6 377)','options éteintes : compare le schéma complet des options d\'un module (valeurs par défaut) à notre config réelle','GitHub Actions + VPS (mode vérifier)','PROPOSÉ 22:51 (pièce 1 de l\'audit des options éteintes)','22:51'],
 ['OpenFeature','open-feature/spec (★1 311)','options éteintes : chaque fonction de notre propre code passe par un interrupteur nommé et visible','VPS','PROPOSÉ 22:51 (pour notre code, pas pour les modules officiels)','22:51'],
 ['flagd','open-feature/flagd (★1 037)','options éteintes : le service qui tient les interrupteurs OpenFeature dans un fichier du dépôt','VPS','PROPOSÉ 22:51 (va avec OpenFeature)','22:51'],
 ['GPTCache','zilliztech/GPTCache (★8 243)','cache sémantique','aucun','REJETÉ 22:15 (LiteLLM a déjà son cache, plus suivi)','22:15'],
 ['Protocole A2A (cartes d\'agents)','a2aproject/A2A (★26 976)','agents qui se parlent','aucun','PROPOSÉ (Backstage n\'a pas encore de type officiel pour les agents A2A)','22:10'],
 ['Registre MCP officiel','modelcontextprotocol/registry (★7 571)','liste des serveurs MCP','aucun','PROPOSÉ','22:10'],
 ['Conteneur honcho-ollama (embeddings nomic-embed-text)','ollama/ollama + plastic-labs/honcho','vecteurs de la mémoire Honcho','tour (Docker)','EN SERVICE (redémarré seul par Docker après l\'arrêt de 22:00)','22:04'],
 ['LatentMAS','Gen-Verse/LatentMAS','communication latente entre agents','tour','NON DISCUTÉ (trouvé dans branchements.json)','22:04'],
 ['Qdrant (stockage de Mem0)','qdrant/qdrant','vecteurs de Mem0','VPS','RETIRÉ avec Mem0 (données gardées)','21:49'],
]
n=len(out)
for r in nouveaux:
    n+=1; out.append([str(n)]+r)

import re as _re, os as _os
def _norm(t): return _re.sub(r'[^a-z0-9]','',t.lower())
_ALIAS={'semrouter':'semanticrouter','pwbrowsers':'playwright','venvlibrosa':'librosa','mem0data':'mem0','autosub':'autosubtitle'}
_INV=_os.path.join(_os.path.dirname(_os.path.abspath(sys.argv[1])),'inventaire','vps.txt')
_texte=_norm(' '.join(' '.join(c) for c in out))
_ignorer={'pycache','logs','lot110','lot1120','lot2130','lot3140','lot4150','modeles'}
if _os.path.exists(_INV):
    for ligne in open(_INV,encoding='utf-8'):
        if ligne.startswith('#') or '|' not in ligne: continue
        typ,nom=ligne.strip().split('|',1)[:2]
        cle=_norm(nom.split('__')[-1].rsplit('.',1)[0] if nom.endswith(('.py','.sh')) else nom.split('__')[-1])
        cle=_ALIAS.get(cle,cle)
        if not cle or cle in _ignorer or cle in _texte: continue
        maison = '__' not in nom and typ=='vole'
        n+=1; out.append([str(n), nom+' ('+('fichier ou dossier maison' if maison else typ)+')', 'à identifier', 'rôle à lire dans le code', 'VPS (~/empire-ia/vole)' if typ=='vole' else 'VPS ('+typ+')',
                          ('MAISON À REMPLACER (trouvé par l\'inventaire, module officiel à trouver)' if maison else 'NON INSCRIT (trouvé par l\'inventaire, à identifier)'), 'inventaire'])
FIN=[
 ['MADR (Markdown Architectural Decision Records)','adr/madr (★2 732)','format des décisions d\'architecture, remplace adr-tools qui n\'est plus suivi','dépôt','PROPOSÉ 23:10 (verdict de l\'audit : adr-tools à remplacer)','23:10'],
 ['Backstage Tech Insights','backstage/community-plugins (★433, plugin tech-insights)','vérifie chaque composant du catalogue contre des règles (version, sonde, option)','Backstage','PROPOSÉ 23:10 (va avec Backstage)','23:10'],
 ['Nomad Autoscaler (mise à l\'échelle des apps + du cluster)','hashicorp/nomad-autoscaler (★479, v0.6.0, MPL-2.0, poussé le 06/12/2026)','étend le travail partout où il y a des ressources libres (« comme l\'eau ») : plus de copies d\'une app quand elle est chargée, et un appareil de plus quand le cluster manque de place','tour (dépend de Nomad)','DÉCIDÉ 23:12 (dépend de Nomad, rien installé tant que Nomad ne tourne pas)','23:12'],
 ['MCP Instagram (compte pro)','joinhackyard/instagram-account-mcp (★2) ; comparé : mikusnuz/meta-mcp (★39, npm 2.2.2 du 19/10/2026)',"publier Reels, stories, carrousels, répondre commentaires et DM, statistiques, par l'API officielle de Meta",'VPS (Hermes)','DÉCIDÉ 23:50 (« je dis OK ») ; attend ton app Meta (ton étape)','23:50'],
 ['MCP Pages Facebook','HagaiHen/facebook-mcp-server (★242, push 14/12/2026)','publier, planifier, modérer les commentaires, statistiques de Page, par la Graph API','VPS (Hermes)','PROPOSÉ 23:50','23:50'],
 ['MCP Meta Ads (officiel Meta)','mcp.facebook.com/ads (hébergé par Meta, sorti le 16/07/2026)','campagnes, pubs, rapports','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP TikTok (publication + statistiques)','IvanBBaev/tiktok-mcp (★2, push 07/12/2026) ; outils TikTok du connecteur Higgsfield officiel (non testés)',"publier vidéos et carrousels, planifier, statistiques, par l'API officielle de TikTok",'VPS (Hermes)','PROPOSÉ 23:50','23:50'],
 ['MCP TikTok Ads (officiel TikTok)','business-api.tiktok.com/open_mcp (hébergé par TikTok)','pubs TikTok seulement','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP YouTube','pauling-ai/youtube-mcp-server (★44, PyPI youtube-studio-mcp 0.3.1 du 23/10/2026)','téléverser, miniatures, répondre aux commentaires, statistiques, par les API officielles de YouTube','VPS (Hermes)','PROPOSÉ 23:50','23:50'],
 ['MCP Canva (officiel Canva)','api.canva.com/connect/v1/mcp (hébergé, annoncé le 27/10/2026)','créer, modifier, exporter des visuels et vidéos','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP Higgsfield (officiel Higgsfield)','mcp.higgsfield.ai/mcp (hébergé)','images, vidéos, Genjutsu, Soul ; consomme des crédits','Hermes (distant)','PROPOSÉ 23:50 (déjà branché dans Claude)','23:50'],
 ['MCP Whop (officiel Whop)','mcp.whop.com/mcp ; whopio/whop-mcp-server (★5)','produits, adhésions, paiements Whop','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP Amazon Creators (affiliation)','houtini-ai/amazon-creators-mcp (★4, npm 0.4.3 du 25/10/2026)','chercher des produits et faire les liens affiliés, par la Creators API officielle (demande 10 ventes en 30 jours)','VPS (Hermes)','PROPOSÉ 23:50','23:50'],
 ['MCP Telegram','chigwell/telegram-mcp (★2 247, push 15/12/2026)','lire et envoyer tes messages Telegram','VPS (Hermes)','PROPOSÉ 23:50','23:50'],
 ['MCP Google (Gmail, Drive, Docs, Sheets, Agenda), officiel Google','serveurs MCP distants de Google (developers.google.com/workspace) ; repli taylorwilsdon/google_workspace_mcp (★3 667)','courriel, fichiers, agenda','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP GitHub (officiel GitHub)','github/github-mcp-server (★35 301)','dépôts, demandes de changement, Actions','Hermes','PROPOSÉ 23:50','23:50'],
 ['MCP Cloudflare (officiel)','mcp.cloudflare.com ; cloudflare/mcp (★1 269)',"toute l'API Cloudflare (tunnels, DNS, Access)",'Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP Hostinger (officiel)','hostinger/mcp (★184, npm @hostinger/mcp 10.12.4 du 15/12/2026)','VPS, domaines, DNS, facturation Hostinger','VPS (Hermes)','PROPOSÉ 23:50','23:50'],
 ['MCP Stripe (officiel)','mcp.stripe.com ; stripe/ai (★2 136)','lire et gérer Stripe (paiements du Défi du 1 $)','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP Shopify (officiel)','Shopify MCP (mcp.shopify.com, accès anticipé)','gérer la boutique : produits, données','Hermes (distant)','PROPOSÉ 23:50','23:50'],
 ['MCP Railway (officiel)','railway mcp dans railwayapp/cli (★638, @railway/cli 5.89.3)','projets, déploiements, journaux Railway','VPS','PROPOSÉ 23:50','23:50'],
 ['MCP Langfuse (intégré)','point /api/public/mcp de langfuse/langfuse','prompts, traces, scores','VPS','PROPOSÉ 23:50','23:50'],
 ['MCP Prefect (officiel, lecture seule)','PrefectHQ/prefect-mcp-server (★58, bêta)','surveiller flows et exécutions','VPS','PROPOSÉ 23:50','23:50'],
 ['MCP Nomad',"kocierik/mcp-nomad (★61) ; HashiCorp n'en publie pas pour Nomad",'jobs, nœuds du cluster','tour','PROPOSÉ 23:50 (après Nomad)','23:50'],
 ['MCP Microsoft (Outlook, OneDrive)','Softeria/ms-365-mcp-server (★1 222, 0.206.0)','courriel, agenda, OneDrive Microsoft','Hermes','PROPOSÉ 23:50','23:50'],
 ['Générateur MCP depuis une API officielle','PrefectHQ/fastmcp (★29 002, FastMCP.from_openapi, 4.2.10)','fabrique un MCP pour tout service qui a une API officielle mais pas de MCP','VPS','PROPOSÉ 23:50','23:50'],
 ['CLI-Anything','HKUDS/CLI-Anything (★73 894)',"fabrique une CLI pour un logiciel qui n'en a pas (pas un MCP)",'aucun','PROPOSÉ 23:50 (seulement si un logiciel sans CLI ni API se présente)','23:50'],
 ['ruff --fix','astral-sh/ruff (★51 9xx, 0.17.7)','répare le code Python sans aucun appel LLM','VPS (pre-commit)','PROPOSÉ 00:20 (couche à 0 appel avant tout agent)','00:20'],
 ['ansible-lint --fix','ansible/ansible-lint (★3 9xx, 26.11.1)','répare les fichiers Ansible sans aucun appel LLM','VPS (pre-commit)','PROPOSÉ 00:20 (couche à 0 appel)','00:20'],
 ['shellcheck + shfmt','koalaman/shellcheck (★40 5xx, v0.12.0) + mvdan/sh (★9 3xx, v3.15.0)','répare les scripts shell sans aucun appel LLM','VPS (pre-commit)','PROPOSÉ 00:20 (couche à 0 appel)','00:20'],
 ['Aider (mode un seul coup)','Aider-AI/aider (★50 5xx, 0.86.2)','répare ce qui reste en 1 appel (jusqu\'à 3 si lint ou test échoue), branché sur GLM','VPS','PROPOSÉ 00:20 pour remplacer OpenHands (65) : 1 à 4 appels au lieu de 20 à 100','00:20'],
 ['mini-swe-agent (secours, plafond de pas)','SWE-agent/mini-swe-agent (★10 6xx, 2.4.6)','seulement si Aider échoue, avec un plafond bas','VPS','PROPOSÉ 00:20 (secours)','00:20'],
 ['Agent Skills (standard ouvert), une compétence par rôle','agentskills/agentskills (★28 172), lu nativement par Hermes Agent v0.23.2',"donne à chaque agent (montage, publication, recherche, boutique…) ses règles écrites, ses exemples gagnants et l'obligation de relire ses sources avant d'agir",'VPS (Hermes)','DÉCIDÉ 00:52 (Ocyan « OK met a jour la liste »)','00:52'],
 ['Juge LLM calibré dans Langfuse (porte de qualité)','langfuse/langfuse (★38 657, évaluateurs LLM-as-a-judge) ; méthode de Hamel Husain (accord > 90 % en environ 3 tours)',"bloque le travail médiocre avant publication ; calibré sur 30 à 50 verdicts réussi/raté donnés par Ocyan",'VPS (Langfuse)','DÉCIDÉ 00:52 (Ocyan « OK met a jour la liste ») ; à calibrer sur 30 à 50 de tes verdicts','00:52'],
 ['Jeux de tests et expériences Langfuse (non-régression)','langfuse/langfuse (datasets + experiments, déjà en service)',"rejoue les mêmes cas après chaque changement de compétence ou de modèle ; remplace promptfoo, retiré le 16/12 00:04",'VPS (Langfuse)','DÉCIDÉ 00:52 (Ocyan « OK met a jour la liste »)','00:52'],
 ['DSPy + GEPA (amélioration automatique des consignes)','stanfordnlp/dspy (★39 540, 3.5.0) + gepa-ai/gepa (★7 852, 0.1.4)',"réécrit les consignes de chaque rôle à partir des verdicts du juge ; plus tard, une fois le juge calibré",'tour (sans LLM local : appels GLM)','DÉCIDÉ 00:52 (Ocyan « OK ») ; plus tard, une fois le juge calibré','00:52'],
 ['Ootto (consignes Reels Instagram)','Ootto-AI/claude-content-skills (MIT, environ 30 compétences ; ★ entre 627 et 707 selon la page lue, non revérifié aujourd\'hui) ; Ootto-AI/claude-instagram-autopilot (★~28) ; c\'est la version gratuite du produit payant ootto.ai',"Reel viral trouvé, analysé (accroche, structure, rythme), 10 accroches classées, script 30 à 45 s, légende, réponse aux commentaires, gagnants gardés ; principe : l\'accroche porte 80 %, copier le format jamais les mots",'VPS (Hermes, format Agent Skills)','PROPOSÉ 01:05 : installer ses compétences dans Hermes (ligne 258), sans sa publication automatique ; chez toi : etat/ootto_ugc_bak','01:05'],
 ['rea-unlimited','introuvable en public ; le plus proche et officiel : compétence rea-growth de superdesigndev/treg (ligne 274) ; chez toi : ~/empire-ia/rea (rea_hebdo.py, concurrents.json)','veille hebdomadaire des concurrents','VPS','NON MESURÉ (lot 5 lit ce qu\'il produit)','00:18'],
 ['Prefect Automations (déclencheurs d\'événements : compétence lancée par réflexe)','PrefectHQ/prefect (★24.3k lu le 02/12, non revérifié ; déjà en service, ligne 19)',"quand un événement arrive (nouveau compte, lundi matin, nouveau concurrent), Prefect lance Hermes avec LA compétence nommée, sans que personne décide ; nom officiel : déclenchement par événement (event-driven trigger)",'VPS (Prefect)','PROPOSÉ 01:05','01:05'],
 ['Règle d\'autorisation agentgateway : une clé par programme','agentgateway/agentgateway v1.8.1 (déjà décidé, ligne 169), politiques apiKey + authorization',"rend un appel sans nom impossible : sans clé 401, mauvaise clé 401, programme non autorisé 403 ; la clé écrit elle-même le nom de l\'appelant (testé 16/12 01:00)",'VPS','PROPOSÉ 01:05 (part avec la bascule agentgateway)','01:05'],
 ['Règle Semgrep « appel sans clé » en pre-commit','semgrep/semgrep (★17.3k, v1.182.0, non revérifié aujourd\'hui ; déjà ligne 53)',"refuse un commit dont le code appelle la passerelle sans clé ; couvre seulement le code du dépôt",'dépôt','PROPOSÉ 01:05','01:05'],
 ['pgBackRest (Postgres sans perte)','pgbackrest/pgbackrest (★4.4k, MIT, v2.59.1 du 17/08/2026, non revérifié aujourd\'hui)',"archive chaque écriture de Postgres (WAL) en continu et sait revenir à n\'importe quelle seconde ; nom officiel : point-in-time recovery",'VPS (Langfuse, Honcho)','PROPOSÉ 01:05 (zéro perte)','01:05'],
 ['restic (fichiers sans perte)','restic/restic (★37.1k, BSD-2, 0.19.1 du 05/07/2026, non revérifié aujourd\'hui)',"sauvegarde chiffrée et dédoublonnée des fichiers vers un autre appareil et un autre lieu ; règle 3-2-1",'VPS, tour, portable','PROPOSÉ 01:05 (zéro perte)','01:05'],
 ['Litestream (SQLite sans perte)','benbjohnson/litestream (v0.5.18 du 03/11/2026, non revérifié aujourd\'hui)',"copie chaque écriture des bases SQLite (ottoo.db, base de agentgateway) à la seconde",'VPS','PROPOSÉ 01:05 (zéro perte)','01:05'],
 ['NATS JetStream, écriture disque à chaque message','nats-io/nats-server (déjà ligne 40), option sync_interval: always',"un message accepté est sur le disque avant la réponse ; une panne de courant n\'en perd aucun",'VPS','PROPOSÉ 01:05 (zéro perte)','01:05'],
 ['Transactions + résultats persistés Prefect','PrefectHQ/prefect (déjà ligne 19), transaction avec clé + persist_result',"une tâche coupée en plein milieu reprend là où elle était, sans refaire ce qui est fini ; nom officiel : durable execution, idempotence",'VPS, tour','PROPOSÉ 01:05 (zéro perte)','01:05'],
 ['Nomad : reprise ailleurs + photo de l\'état','hashicorp/nomad 2.1.1 (déjà ligne 42) : blocs reschedule et ephemeral_disk sticky/migrate, job périodique « nomad operator snapshot save »',"un appareil qui tombe : ses jobs repartent ailleurs ; l\'état du cluster est photographié chaque heure",'tour, VPS','PROPOSÉ 01:05 (zéro perte)','01:05'],
 ['Temporal (exécution durable, référence)','temporalio/temporal (★23.7k, non revérifié aujourd\'hui ; déjà ligne 87)',"le meilleur du marché pour l\'exécution durable, mais lourd et double Prefect",'aucun','ÉCARTÉ 01:05 par Claude (proposition) : Prefect fait le même travail ici','01:05'],
 ['REA Growth (analyse de croissance des concurrents)','compétence rea-growth dans superdesigndev/treg (★10.6K selon claudemarketplaces, non revérifié)',"13 étapes de données sur un concurrent (dont les bibliothèques de pubs Meta, TikTok, Google), 10 actions classées et un plan de 14 jours, plafond 3 $ par analyse",'VPS (Hermes)','PROPOSÉ 01:05 (le plus proche officiel de rea-unlimited)','01:05'],
 ['Onyx (recherche dans tout ton savoir, branchée aux agents)','onyx-dot-app/onyx (★33.1k lu le 31/10, MIT édition communauté, v5.0.4 du 03/11, non revérifié aujourd\'hui)',"indexe Gmail, Drive, GitHub, Slack, le web (50+ connecteurs) et les fichiers poussés depuis chaque appareil ; serveur MCP officiel pour Hermes et Claude ; nom officiel : enterprise search",'tour (index) ; script d\'envoi sur VPS, tour, portable','PROPOSÉ 01:05 (Ocyan 01:00 « scanner absolument tout »)','01:05'],
 ['TruffleHog (détection des secrets sur tout le disque)','trufflesecurity/trufflehog (★28.8k lu le 31/10, AGPL-3.0, v3.99.8 du 02/11, non revérifié aujourd\'hui) ; secours : mongodb/kingfisher (Apache-2.0)',"trouve et vérifie en direct 800+ types de secrets ; le fichier qui en contient n\'entre pas dans l\'index, seule sa place est notée",'VPS, tour, portable','PROPOSÉ 01:05','01:05'],
 ['OpenBao (coffre des secrets)','openbao/openbao (★8.8k lu le 30/10, MPL-2.0, v2.7.1 du 01/10/2026, non revérifié aujourd\'hui)',"garde les secrets trouvés ; l\'index ne garde que « quel secret, où » ; même API que Vault, que Nomad sait lire (à tester avant)",'tour','PROPOSÉ 01:05','01:05'],
 ['Scrapling (collecte web pour l\'expertise)','D4Vinci/Scrapling (★106k lu le 25/11, BSD-3, aucune version publiée sur GitHub ; nommé par Ocyan 01:03)',"pages et sites entiers en Markdown pour les LLM, analyse qui se réadapte quand un site change, araignées avec reprise, serveur MCP",'tour','PROPOSÉ 01:05 (gagnant devant Crawl4AI)','01:05'],
 ['Crawl4AI','unclecode/crawl4ai (★84.6k lu le 01/10, Apache-2.0, v0.9.6 du 20/11, non revérifié aujourd\'hui)','collecte web en Markdown pour LLM','tour','ÉCARTÉ 01:05 par Claude (proposition) : Scrapling fait le même travail avec plus d\'adoption et un MCP','01:05'],
 ['Firecrawl','firecrawl/firecrawl (★213.7k lu le 30/11, AGPL-3.0)','collecte web en Markdown pour LLM','aucun','ÉCARTÉ 01:05 par Claude (proposition) : la version auto-hébergée n\'a pas son moteur anti-blocage ni ses fonctions agents, réservés au cloud payant','01:05'],
]
for r in FIN:
    n+=1; out.append([str(n)]+r)

# Qui a décidé (règle d'Ocyan 15/12 23:17 : « je n'ai jamais personnellement dit oui ou non à 82 modules »).
# « Ocyan » seulement là où un message de lui le dit, avec la date. Le reste des verdicts de l'audit = proposé.
OCYAN={'57':'Ocyan 21:24 « Oui, arrête Mem0 »','209':'Ocyan 21:24 « Oui, arrête Mem0 »','197':'Ocyan 21:24 « Oui, arrête Mem0 » (stockage de Mem0)',
 '66':'Ocyan 21:21 « pas de llm sur le processeur de la tour »','96':'Ocyan 21:21 « pas de llm sur le processeur de la tour »',
 '94':'Ocyan 05:34 « ça me convient tkt »','95':'Ocyan 15/12 (a choisi de ne pas l\'ajouter)',
 '89':'Ocyan 19:06, règle « rien de homemade »','90':'Ocyan 19:06, règle « rien de homemade »',
 '16':'Ocyan 23:12 « oui, mode appliquer sur le VPS et la tour »','11':'Ocyan 23:12 « oui, mode appliquer sur le VPS et la tour »'}
OUI_2331={'80','81','83','84','85','86','87','88','91','111','113','122','123','161','192','18','21','30','133','145','195','214','217','222','224','225','127','128','129','92','75'}
QUESTION_2331={'25','27','121','149','31','46','60','62','63','65','68','210','212','73','220','77','103','137','143','198','144','208','215','93','107','218','33','82','156','165','166','167','168','170','171','172','174','179','182','194','196'}
SECURITE={'97':'Claude, refus de sécurité (pas à trancher)'}
VERDICT={}
import re as _r2
for _l in open('/mnt/project-files/audit-modules/verdicts_modules.md',encoding='utf-8'):
    if _r2.match(r'^\| \d+ \|',_l):
        _c=[x.strip() for x in _l.strip('|').split('|')]; VERDICT[_c[0]]=_c[6].replace("PROPOSÉ PAR CLAUDE, EN ATTENTE D'OCYAN : ",'')
def decide(c):
    k=c[0]; v=VERDICT.get(k,'').upper()
    if k in OCYAN: return OCYAN[k]+(' ; Hindsight, OpenRouter, Portkey : proposé par Claude, en attente d\'Ocyan' if k=='88' else '')
    if k=='88': return 'Ocyan 21:24 pour Mem0 ; Ocyan 23:31 pour Hindsight, OpenRouter, Portkey'
    if k in SECURITE: return SECURITE[k]
    if k in OUI_2331:
        t='Ocyan 23:31 (« pour les choses que je n\'ai pas répondu précisément considère que j\'approuve »)'
        return ('rejet : ' if v.startswith('CONFIRMÉ') else 'retirer : ')+t
    if k=='169': return 'Ocyan 16/12 00:04 « on fait tout ce soir » (remplace LiteLLM ce soir, aucun repli)'
    if k=='112': return 'Ocyan 16/12 00:04 « je veux osquery »'
    if k in ('60','62'): return 'retirer : Ocyan 16/12 00:04 (« on garde langfuse »)'
    if k in ('63','68'): return 'retirer : Ocyan 16/12 00:04 « si tu es sur à 200% OK » ; preuve lot 4 : Hermes « Task Delegation » activé'
    if k=='65': return 'Ocyan 16/12 00:04 : pas OpenHands si un module fait mieux avec moins d\'appels ; Claude propose Aider (256), en attente'
    if k=='228': return 'Ocyan 15/12 23:12 (« comme l\'eau ») ; 16/12 00:04 « le plus vite possible »'
    if k=='251': return 'Ocyan 16/12 00:18 « je prend fastmpc »'
    if k=='232': return 'proposé par Claude 23:50 ; Ocyan 16/12 00:18 OK pour créer l\'app TikTok et cliquer « Autoriser »'
    if k in ('258','259','260','261'): return 'Ocyan 16/12 00:52 « OK met a jour la liste si pas fait »'
    if k.isdigit() and int(k)>=264: return 'proposé par Claude 16/12 01:05, en attente d\'Ocyan'+(' ; Scrapling nommé par Ocyan 01:03' if 'Scrapling' in c[1] else '')
    if k in ('262','263'): return 'déjà chez Ocyan (00:18 « j\'ai deja ootto et rea-unlimited mais aucun résultat ») ; garder ou remplacer : en attente d\'Ocyan'
    if k.isdigit() and int(k)>=258: return 'proposé par Claude 16/12 00:40, en attente d\'Ocyan'
    if k.isdigit() and int(k)>=253: return 'proposé par Claude 16/12 00:20, en attente d\'Ocyan'
    if k=='229': return 'Ocyan 23:50 « je dis OK » ; 16/12 00:18 OK pour créer l\'app Meta et cliquer « Autoriser »'
    if k in ('171','179'): return 'Ocyan 23:50 « je dis OK »'
    if k in ('93','107'): return 'rejet : Ocyan 23:50 (d\'accord tant que l\'équivalent officiel fait le même travail)'
    if k=='103': return 'part avec LiteLLM ce soir (Ocyan 23:50 « à quoi bon » et 16/12 00:04 « on fait tout ce soir »)'
    if k.isdigit() and 230<=int(k)<253: return 'proposé par Claude 23:50, en attente d\'Ocyan'
    if k in ('171','179'): return 'plus proposé au retrait (23:45 : pourrait servir, voir reponses_ocyan.md) ; en attente d\'Ocyan'
    if k=='103': return 'garder tant que LiteLLM reste ; Ocyan a posé une question 23:31'
    if k=='218': return 'garder tel quel ; Ocyan 23:31 : module maison à remplacer par un module officiel, en attente'
    if k in QUESTION_2331: return ('rejet' if v.startswith('CONFIRMÉ') else 'retirer')+' : proposé par Claude ; Ocyan a posé une question 23:31, réponse dans audit-modules/reponses_ocyan.md'
    for mot,txt in (('RETIRER','retirer'),('REMPLACER','remplacer'),('CONFIRMÉ','rejet ou retrait'),('ÉCARTÉ','écarter')):
        if v.startswith(mot): return txt+' : proposé par Claude, en attente d\'Ocyan'
    st=c[5]
    if st.startswith(('DÉCIDÉ','REJETÉ','RETIRÉ','Mem0 RETIRÉ','RETRAIT EN COURS')): return 'non noté (à retrouver dans la conversation)'
    return 's.o.'
for c in out:
    if c[0] in ('93','107'): c[5]='REJETÉ (Ocyan 23:50 : d\'accord tant que l\'équivalent officiel fait le même travail) : '+c[5].split(' : ',1)[-1]
    if c[0]=='103': c[5]+=' ; part ce soir avec LiteLLM (lot 4 : arrêté seulement si la bascule vers agentgateway réussit ; « même appel deux fois » va au cache_policy de Prefect et aux skills Hermes)'
    if c[0]=='169': c[5]='EN COURS (Ocyan 16/12 00:04 « on fait tout ce soir ») : lot 4 sans bascule (essai sans nom d\'appelant, 403 partout) ; lot 5 refait l\'essai avec X-Porte-Appelant, bascule si mêmes réponses que LiteLLM, retour automatique sinon'
    if c[0]=='251': c[5]='DÉCIDÉ (Ocyan 16/12 00:18 « je prend fastmpc ») : sert à fabriquer un MCP pour chaque service qui a une API mais pas de MCP'
    if c[0]=='112': c[5]='DÉCIDÉ (Ocyan 16/12 00:04) : rôle osquery, ligne sudo (tag root)'
    if c[0]=='62': c[5]='RETRAIT EN COURS (Ocyan 16/12 00:04) : lot 4, phoenix.service inactif ; données gardées ; Langfuse reste'
    if c[0]=='60': c[5]='RETRAIT EN COURS (Ocyan 16/12 00:04) : lot 4, aucune unité promptfoo trouvée en marche ; données gardées ; non-régression → jeux de tests Langfuse'
    if c[0] in ('63','68'): c[5]='RETRAIT EN COURS (Ocyan 16/12 00:04 « si tu es sur à 200% OK » ; preuve lot 4 : Hermes « Task Delegation ») : lot 5 arrête et désactive, fichiers gardés, appelants listés'
    if c[0]=='228': c[5]='EN COURS (job nomad/jobs/autoscaler.nomad.hcl, binaire 0.6.0 à somme vérifiée ; ligne sudo tag root)'
    if c[5].startswith('REJETÉ') and c[0] not in OCYAN and c[0] not in SECURITE and c[0] not in OUI_2331 and c[0] not in ('93','107'):
        c[5]='PROPOSÉ PAR CLAUDE (rejet), EN ATTENTE D\'OCYAN : '+c[5]
from collections import Counter
cat=Counter(); 
def classe(s):
    for k in ['EN SERVICE','ROUGE','RETRAIT EN COURS','RETIRÉ','DÉCIDÉ','À PROUVER','PROPOSÉ','À L\'ÉTUDE','MAISON À REMPLACER','NON INSCRIT','PAUSE','NON DISCUTÉ','REJETÉ','EN COURS','NON MESURÉ']:
        if s.startswith(k) or s.startswith('Mem0 RETIRÉ') and k=='RETIRÉ': return k
    return 'AUTRE'
OPTIONS={'23':'fallbacks éteints avec raison écrite (règle d\'Ocyan : aucun repli) ; le reste à mesurer',
         '1':'plugins qqbot et weixin allumés sans usage connu ; empire-parler éteint sans raison écrite ; le reste à mesurer'}
def options(c):
    st=classe(c[5])
    if st in ('REJETÉ','RETIRÉ','À L\'ÉTUDE','PROPOSÉ'): return 's.o.'
    for k,v in OPTIONS.items():
        if c[0]==k: return v
    return 'à mesurer'
for c in out: cat[classe(c[5])]+=1
pas=sum(v for k,v in cat.items() if k in ('MAISON À REMPLACER','NON INSCRIT','ROUGE','RETRAIT EN COURS','DÉCIDÉ','À PROUVER','NON DISCUTÉ','PAUSE','EN COURS','NON MESURÉ'))
h=f"""# Registre des modules d'Empire IA (tous ceux jamais discutés)

Source de vérité : ce fichier dans le dépôt empire-ia-gitops (docs/REGISTRE_MODULES.md), copié sur le VPS dans ~/empire-ia/etat/registre_modules.md.
Règle d'Ocyan (15/12 21:02 et 22:00) : chaque module discuté est ici pour toujours, même retiré ou rejeté, avec la date de la décision. Le nombre de modules « pas en service » doit tomber à 0.
Mis à jour le 15/12 22:58 UTC. Les lignes « MAISON À REMPLACER » et « NON INSCRIT » sont ajoutées seules par le générateur, à partir de l'inventaire du VPS (docs/inventaire/vps.txt). Base : audit du 15/12 21:20 (97 lignes) + décisions de 21:21 à 22:40 + composants maison du squelette + plugins de Hermes.

## Compte
- Total : {len(out)} modules
""" + "\n".join(f"- {k} : {v}" for k,v in sorted(cat.items(), key=lambda x:-x[1])) + f"""
- **Pas encore en service (à ramener à 0) : {pas}** (MAISON À REMPLACER, NON INSCRIT, ROUGE, RETRAIT EN COURS, DÉCIDÉ, À PROUVER, NON DISCUTÉ, NON MESURÉ, PAUSE, EN COURS). RETIRÉ, REJETÉ, PROPOSÉ et À L'ÉTUDE ne comptent pas : ce sont des décisions.
- Mesure en direct : Gatus, 148 sondes vertes sur 158 à 22:04 UTC. Prochaine étape : une sonde fonctionnelle par ligne, et ce compte sortira de Gatus, pas d'une main.

## Ce que veut dire « en service »
Un module est en service quand sa sonde fonctionnelle Gatus vérifie qu'il fait son vrai travail (une vraie réponse, un vrai résultat), pas seulement que son processus tourne (vivant) ou qu'il est installé.
Il est gardé en service par trois verrous : Ansible en mode appliquer (état voulu started + enabled), systemd Restart=on-failure (relance seule), Gatus (alerte quand le résultat manque).

## Qui a décidé (règle d'Ocyan du 15/12 23:17)
La colonne « Décidé par » dit « Ocyan » seulement quand un message de lui le dit, avec l'heure et ses mots. Tout verdict de l'audit (retirer, remplacer, rejet) est une proposition de Claude qui attend son oui ou son non ; rien n'est retiré ni remplacé avant. Liste à trancher : docs/A_TRANCHER.md.

## Options éteintes sans raison (audit de configuration, règle d'Ocyan du 15/12 22:50)
Chaque option d'un module doit être allumée, ou éteinte avec une raison écrite (ligne dans CHANGEMENTS.md ou un ADR). Une option éteinte sans raison écrite compte comme un défaut.
Méthode, en mode vérifier seulement : CUE (cue-lang/cue) compare le schéma complet des options d'un module à notre config ; Conftest refuse une option éteinte sans raison ; OpenFeature + flagd pour les interrupteurs de notre propre code ; une sonde Gatus par fonction importante. Ordre : LiteLLM ou agentgateway, Hermes, Honcho, Prefect, Gatus.

## Modules
| # | Module officiel | Dépôt officiel | Rôle | Hôte | Statut | Dernière décision (UTC 15/12) | Options éteintes sans raison | Décidé par |
|---|---|---|---|---|---|---|---|---|
"""
body="\n".join("| "+" | ".join(c+[options(c),decide(c)])+" |" for c in out)
open(sys.argv[1],'w').write(h+body+"\n")
print(len(out),dict(cat),pas)
