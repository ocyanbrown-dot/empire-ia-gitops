## 17/12 22:50Z : clés Langfuse du proxy lues à chaque passage du proxy, même quand le play de la tour est sauté (FOCUS point 6, issue #49)
- Au passage rapide, le play de la tour est sauté quand rien de ses fichiers ne change, et ne donnait pas les clés du
  projet Langfuse : le proxy démarrait sans clés et ses traces n'arrivaient nulle part (passage du 17/12 22:04Z : tâche
  des clés sautée). Le play du passage lit lui-même le compose Langfuse de la tour (decouverte.yml du rôle langfuse_tour,
  lecture seule) quand le play de la tour ne l'a pas fait ; le rôle passage_litellm prend ces faits-là.

## 17/12 22:35Z : proxy LiteLLM réparé, il redémarrait en boucle à sa limite de mémoire (FOCUS point 6, issue #49)
- Cause relevée sur le VPS : le conteneur passage-litellm tournait à 10 % des 7,8 Gio du VPS, soit sa limite de 768 Mo, et
  son processus avait 51 s (eau_top_vps.txt 22:18Z) : il redémarrait sans jamais devenir sain, et ces redémarrages
  mangeaient environ 40 % d'un cœur du VPS. Limite portée à 1,5 Go, sonde de santé patiente 180 s au démarrage (demi-cœur
  sur un VPS chargé), compose attend 600 s.
- Un lancement raté ne coupe plus le rôle avant Gatus : les sondes passage-litellm-sante et passage-litellm-preuve sont
  posées quand même (rouge = alerte tout de suite), la cause est écrite dans etat/passage_oblige_echec.txt (état Docker,
  tué faute de mémoire ou non, redémarrages, dernières lignes du journal sans jeton) et le proxy malade est arrêté pour
  rendre le CPU au VPS ; le passage suivant le relance avec le dépôt à jour. Le bilan finit rouge avec la cause.

## 17/12 21:45Z : HolmesGPT branché sur GLM flash par le proxy LiteLLM (FOCUS point 6, issue #49)
- Nouveau rôle holmes_garde (VPS, sans sudo) : image officielle robustadev/holmes:0.49.0 figée par empreinte, configuration
  seulement (modèle openai/glm-flash par le proxy du rôle passage_litellm, Alertmanager et Prometheus de la tour). Jamais
  l'abonnement Claude : les conditions d'Anthropic l'interdisent à une application tierce.
- Une analyse d'une vraie alerte (la plus ancienne qui tire, hors Watchdog), une seule fois, résultat dans
  etat/garde_derive_holmes.txt. Rien n'est lancé tant que le quota de la semaine de Ghost est épuisé
  (etat/ghost_quota.json, remise à zéro lun 21/12 06:00 ET) : le premier passage après la lance.
- Tunnel autossh alertmanager-vers-vps (-L 127.0.0.1:19093 vers 9093 de la tour) : Alertmanager ne répond pas encore sur
  le maillage (etat/maillage.txt du 17/12 21:32 UTC, alertmanager 9093 : NON).

## 17/12 21:30Z : passage obligé, proxy LiteLLM devant chaque appel Claude du VPS (FOCUS point 2 et point 6, issue #49)
- Décidé par Ocyan 17/12 21:12 UTC (« fait ce qui a a faire », « FAIS MARCHER LANGFUSE (EN SERVICE) »).
- Nouveau rôle passage_litellm (VPS, sans sudo) : proxy officiel BerriAI/litellm v1.114.0 et Redis 8.8, images figées
  par empreinte, en conteneurs, sur 127.0.0.1:4000 (unité et port distincts de l'ancienne litellm-glm.service retirée ;
  le 5798 reste à agentgateway, le 6379 à la porte GLM).
- Abonnement en passage direct (méthode officielle LiteLLM « Claude Code Max subscription ») : aucune clé API, aucun jeton
  dans Git ni GitHub. Claude Code du VPS (Hermes, son SDK Agent) passe par le proxy par le réglage officiel
  env.ANTHROPIC_BASE_URL de ~/.claude/settings.json, posé seulement si le proxy répond, si son cache répond et si un faux
  jeton revient refusé par Anthropic lui-même ; retiré sinon (le proxy ne coupe jamais Claude). Le verrou
  allowedProviders viendra après la preuve des appels réels.
- Cache exact Redis sur /v1/messages (24 h). Cache sémantique NON allumé : la doc officielle de LiteLLM
  (proxy/caching_semantic) dit qu'il rejoue de vieilles réponses sur le trafic d'agents, et tout ce trafic est agent.
- Rappel Langfuse de LiteLLM vers le Langfuse de la tour par un nouveau tunnel langfuse-vers-vps (host_vars/vps.yml,
  -L 127.0.0.1:13100 vers 127.0.0.1:3100 de la tour), clés du projet lues sur la tour (fichier 0600 du VPS).
- Preuve toutes les 15 min (preuve_passage.py, ajouté à ci/regles/pieces_depot.txt : aucun module officiel ne compte
  dans Langfuse les appels écrits par LiteLLM ; Sloth/Prometheus le remplaceront quand la fiche du module aura sa règle) :
  etat/passage_oblige.txt (appels tracés, servis par le cache), battement Gatus passage-litellm-preuve, sonde
  passage-litellm-sante.
