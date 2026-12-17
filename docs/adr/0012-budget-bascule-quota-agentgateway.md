# 12. Part de bascule_quota dans la semaine Ghost : budgets agentgateway, pas LiteLLM

- Statut : accepté
- Date : 17/12/2026
- Revoir le : 21/12/2026 07:00 ET (après le reset Ghost de lun 06:00 ET : canari-budget-bascule et
  budget-bascule-semaine doivent être verts, et bascule_quota doit se lire dans /api/budgets/status de la passerelle)
- Décideurs : Ocyan (commande du 17/12 : LiteLLM, clé par appelant, 60 % pour bascule_quota, 40 % gardés pour la
  production ; réponse à la question posée : « arrange toi juste pour que ça passe ») ; ADR 0009 (agentgateway remplace
  LiteLLM, 16/12 00:04)
- Focus servi : point 5 (TROU laissé par l'arrêt de garde_glm.py le 16/12) et point 2 (aucun appel de modèle ajouté :
  le canari coûte 0 jeton)

## Contexte

Mesuré le 17/12 12:05 EST dans porte/logs/porte.jsonl : quota Ghost hebdo de 125 M jetons épuisé mer 16/12 16:35 EST.
bascule_quota (repli Claude -> GLM) a consommé 149,8 M jetons (97,9 %), dont 70 M entre 12 h et 16 h, ~112 k jetons
par appel, 1 330 appels 200. garde_glm.py (rappel dans LiteLLM) était arrêté depuis le 16/12 ; garde_ghost.py n'a démarré
qu'à 20:36, après l'épuisement, et ne coupait qu'à 95 % de la semaine ou à 32,94 $/jour (~160 M jetons flash, plus que
la semaine entière). Production et juges (tos_production, intention-ocyan, garde-glm) en 429 jusqu'au lun 21/12 06:00.

## Décision

1. **Barrière 1, module officiel : agentgateway v1.8.1, déjà sur 127.0.0.1:5798.** Politique `llm.policies.apiKey`
   (mode permissive, clé = en-tête X-Porte-Appelant que chaque programme pose déjà) avec deux budgets en jetons pour
   bascule_quota, gardés dans la base sqlite de la passerelle (survivent à un redémarrage, prouvé) :
   - jour (24h, minuit UTC) : 9,2 M jetons. Une semaine Ghost touche au plus 8 jours UTC : 8 x (9,2 M + 1 appel)
     = 74,8 M <= 60 % de 125 M. C'est ce budget qui tient la semaine Ghost, quel que soit l'alignement. 9,2 M <= 1/7.
   - semaine (7d, alignée sur l'époque Unix, jeu 00:00 UTC) : 74,85 M.
   Au-delà : 429 `budget_exceeded` rendu par la passerelle, sans appel au modèle. Tout autre appelant passe.
   Les chiffres sont dans roles/bascule_glm/defaults/main.yml ; budget_passerelle.py refuse de les poser s'ils ne
   tiennent plus ces règles.
2. **Barrière 2, garde_ghost.py (maison, gardée en attendant une semaine verte)** : coupe bascule_quota à 60 % de la
   semaine Ghost lue chez Ghost (avant 95 %) et à 9,2 M jetons par jour comptés dans le journal de la porte.
3. **Vérificateur indépendant (Gatus, 52-budget-bascule.yaml)** : `canari-budget-bascule` (appelant canari_bascule à
   budget 0, 429 attendu toutes les 10 min, 0 jeton) et `budget-bascule-semaine` (usage de la semaine <= 75 M jetons,
   donc >= 40 % restent à la production). Fiche 360 de docs/SLO_MODULES.json.
4. **Preuve** : `budget_passerelle.py preuve` lance le vrai binaire devant un faux Ghost local ; code 0 seulement si
   bascule_quota est refusé au-delà du budget du jour, puis du budget de la semaine seul (60 %), si tos_production,
   un appelant sans budget et un appel sans nom passent, si le canari est refusé sans appel au modèle et si le refus
   tient après redémarrage. Lancée dans la CI (barrière 1) et sur le VPS avant de toucher la config de production.

## Options écartées

- **Remettre LiteLLM (clés virtuelles, budget_duration 7d, max_budget)**, comme la commande le disait : le port 5798 est
  agentgateway depuis le 16/12 (ADR 0009, retrait demandé par Ocyan) ; les clés virtuelles à budget de LiteLLM exigent
  une base Postgres absente du VPS. Revenir en arrière ajoutait deux modules et un port pour une fonction déjà présente
  dans la passerelle en place.
- **localRateLimit de type tokens d'agentgateway** : seau en mémoire, remis plein à chaque redémarrage, pas de fenêtre
  de 7 jours. Moins sûr que les budgets en base.
- **Seul le plafond du jour à 1/7 du quota (17,86 M)** : 7 x 17,86 M = 125 M, il ne tient pas les 60 %.

## Conséquences

- Positif : la coupure est faite par la passerelle officielle, à l'appel près, sans aucun appel de modèle en plus.
- Négatif, à surveiller : (a) le budget ne s'applique qu'aux appels qui passent par 5798 ; un programme qui appelle la
  porte 5799 en direct sous le nom bascule_quota y échappe (garde_ghost.py le voit encore dans le journal de la porte).
  À mesurer au premier passage : jetons de bascule_quota dans porte.jsonl contre usage.used de la passerelle.
  (b) Un appel est compté après sa réponse ; des appels simultanés peuvent dépasser d'autant (marge d'un appel prévue).
  (c) La config de la passerelle (~/.config/agentgateway/config_prod.yaml, écrite au lot 4) est maintenant modifiée par
  le dépôt : la politique y est fusionnée, le reste du fichier est gardé, copie d'avant gardée à côté.
- La cause de fond (point 2 du focus) reste ouverte : ~112 k jetons par appel de bascule. Le budget limite les dégâts,
  il ne réduit pas la taille des appels.
