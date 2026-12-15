# À trancher par Ocyan : 72 propositions de Claude (audit du 15/12/2026)

Ocyan, 15/12 23:17 UTC : « je n'ai jamais personnellement dit oui ou non à 82 modules ». Sur les 82 (56 retirer + 26 rejets), 9 viennent bien de lui (Mem0 21:24, pas de LLM sur la tour 21:21, jeton Cloudflare 05:34, skipDangerousModePermissionPrompt, « rien de homemade » 19:06) et 1 est un refus de sécurité de Claude (relais aveugle vers GLM). Il reste 72 propositions.
Retirer = arrêter et désactiver ; les données restent sur le disque. Rien ne bouge avant son oui. Les 49 remplacements suivent dans une liste à part.

## Rejets : candidats jamais installés, je propose de ne pas les prendre (17)
80. K3s : Nomad fait déjà la répartition du travail.
81. Ray : fait pour de grosses grappes de calcul, pas pour 2 cœurs.
83. NixOS : réinstaller le VPS ferait le même travail qu'Ansible.
84. Uptime Kuma : Gatus surveille déjà, et se règle par fichier.
85. ansible-nomad : plus mis à jour depuis 16 mois.
86. Plugin mcp-serve de Hermes : n'ouvre pas de vraie session ; l'API Server le fait.
87. Temporal : Prefect fait déjà ce travail, sans serveur de plus.
88. Hindsight, OpenRouter, Portkey : Honcho et la passerelle font déjà ce travail ; Portkey vendu à Palo Alto. (Mem0 : déjà tranché par toi.)
91. Tailscale Funnel, trycloudflare : pas de cadenas, et Funnel ne marche pas avec Headscale.
93. Jeton Claude dans GitHub : une faille de 2026 permettait de prendre un dépôt.
107. Compilateurs de traces (etchplan, determinize, autocompile) : projets inconnus ; skills Hermes et cache font ce travail.
111. Consul : Nomad vérifie déjà la santé des services.
113. Syft : Trivy fait la même liste et vérifie les failles en plus.
122. Dependabot : Renovate fait déjà les mises à jour.
123. Fleet : demande MySQL et Redis pour 3 machines.
161. OpenRewrite : fait pour Java, notre code est en Python.
192. GPTCache : plus de version depuis 2 ans ; la passerelle fait déjà le cache.

## Retraits : doublons de ce qui tourne déjà (35)
18. Minuteries gitops-horaire et derive-check : même travail que la minuterie GitOps.
21. Tunnel autossh Prefect vers la tour : le maillage Headscale relie déjà la tour.
25. Bascule GLM (bascule_glm.py et ses minuteries) : la passerelle basculerait elle-même.
27. Porte 5799 : deux gardiens l'un derrière l'autre ; agentgateway ferait la garde.
30. Réconciliateur webhook : ansible-pull fait déjà la réconciliation.
31. StackStorm : doublon d'Event-Driven Ansible et de Prefect, très lourd.
46. aide : osquery surveille déjà les fichiers.
60. promptfoo : Langfuse juge déjà les réponses.
62. Arize Phoenix : Langfuse garde déjà les traces.
63. CrewAI : Hermes joue déjà les rôles d'agents.
65. OpenHands : Claude Code et Codex réparent déjà ; trop lourd pour le VPS.
68. smolagents : Hermes appelle déjà les outils ; il est en rouge.
73. RouteLLM : projet arrêté ; la passerelle choisit déjà le modèle.
77. Cron « Perfection des skills » de Codex : Hermes améliore déjà ses skills ; il mange le quota Codex.
103. Cache Redis de LiteLLM : part avec LiteLLM si agentgateway le remplace.
121. garde_glm : la passerelle fait déjà le plafond de budget.
133. routeur_modeles.py : son cran qwen est mort ; un nom de modèle suffit.
137. coeur-veille : Gatus et Netdata surveillent déjà ; aucun travail prouvé.
143. strangler-executeur : aucun signe de vie depuis 5 h ; le dépôt GitOps fait ce travail.
144. cerveau_entite : Hermes est déjà le cerveau.
145. GARDE CoVe : 3 ou 4 appels par réponse, trop cher ; Langfuse vérifie déjà.
149. budget_glm.json et passation_quota.md : le budget vivrait dans la passerelle.
195. Ligne honcho-ollama du registre : le même conteneur compté deux fois (le conteneur lui-même reste à ta décision).
198. agent_crewai.py : agent factice, jamais lancé.
208. liaison_entites : table maison ; le modèle comprend déjà la frustration.
210. openhands_reparateur.py : va avec OpenHands.
212. otlp_phoenix.py : va avec Phoenix.
214. prix_litellm.py : sert seulement le routeur maison.
215. rag_skills.py : Hermes présente déjà ses skills au modèle.
217. remediation_runbooks.py : 2e chemin de réparation en double.
218. repli_refus.py : teste un repli, contraire à ta règle « aucun fallback ».
220. signal_routellm.py : RouteLLM abandonné.
222. sonde_flow.py : même travail que sonde_branchement.sh.
224. verif_atomes.py : même travail que sonde_branchement.sh.
225. verif_modules.py : teste seulement des modules proposés au retrait.

## Retraits : plugins, Gemini, Open WebUI (5)
127. Plugin Hermes google : un accès Gemini direct qui contourne la passerelle.
128. Plugin Hermes mobile-app-connector : 16 outils de téléphone, aucun téléphone relié.
129. Plugins Hermes qqbot et weixin : aucun usage.
92. Gemini gratuit : Google peut lire les requêtes du palier gratuit.
75. Open WebUI : en pause depuis le 8/12 par toi ; Hermes sert déjà de chat.

## Retraits : jamais installés, on les enlève seulement de la liste des choix (15)
33. Keep : Gatus envoie déjà les alertes.
82. exo : demande un LLM local, interdit sur la tour.
156. Build Your Own Radar : on garde la méthode, pas l'outil.
165. Portkey : vendu à Palo Alto, ajoute du délai.
166. Agent Router : demande Kubernetes.
167. TensorZero : dépôt archivé.
168. Kong : trop lourd, fonctions IA payantes.
170. new-api : fait pour revendre des accès API.
171. claude-code-router : agentgateway sert déjà Claude Code.
172. Higress : fait pour Kubernetes.
174. Voyager : code de recherche abandonné.
179. instagram-account-mcp : 2 étoiles et il tiendrait les accès de ton compte.
182. ProactiveAgent : aucun travail chez nous.
194. Registre MCP officiel : pas fait pour être installé chez soi.
196. LatentMAS : demande des modèles Qwen locaux sur GPU.

## Comment répondre
« oui à tout », ou « oui sauf 25, 27 » (les numéros que tu gardes).
