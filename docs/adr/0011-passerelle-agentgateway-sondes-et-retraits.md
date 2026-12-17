# 11. Passerelle agentgateway : sondes adaptées, LiteLLM désactivé, evolution-traits retiré (TROU noté)

- Statut : accepté
- Date : 17/12/2026
- Revoir le : 21/12/2026 07:00 ET (après le reset Ghost de lun 06:00 ET : les sondes GLM doivent repasser au vert)
- Décideurs : Ocyan (ADR 0009 : agentgateway remplace LiteLLM, 16/12 00:04 et 16:25 ; FOCUS point 5, 17/12 15:22)
- Focus servi : point 5, « zéro maison, mais jamais retiré sans suite »
- Numérotation : suit les ADR de ~/empire-ia/docs/adr (0009 : agentgateway ; 0010 : etat_runtime, autre session du
  17/12). Premier ADR rangé dans ce dépôt ; le prochain prend 0012, où qu'il soit rangé.

## Contexte et problème

Trois restes de retraits mal suivis, constatés le 17/12 :

1. `evolution-traits.service` et `.timer` (systemd utilisateur, VPS) lancent `scripts/evolution.py`, supprimé par le
   commit e13a8006 de ~/empire-ia (lot zéro maison). Exit 2 à chaque passage de la minuterie.
2. La passerelle LLM 127.0.0.1:5798 est agentgateway (ADR 0009), mais la sonde Gatus `modules/l41-litellm-http`
   vise encore LiteLLM. Les sondes GLM (`transaction-glm`, `repli-quota-glm`, `garde-glm`) sont rouges sur un 429 de
   Ghost (quota hebdo épuisé), lu comme une panne alors que rien n'est cassé (FOCUS, Ocyan 17/12 16:09).
3. `litellm-glm.service` existe encore et se dispute le port 5798 avec agentgateway.

## Décision

1. **evolution-traits : retiré, TROU noté.** Le remplaçant officiel désigné dans docs/PIECES_MAISON.md est
   DSPy + GEPA sur les jeux de données Langfuse (registre 261). Il n'est pas installé (« plus tard, une fois le juge
   calibré ») : rien d'officiel où brancher l'unité. Le rôle `modules_retires` l'arrête, la désactive, retire ses deux
   fichiers d'unité et efface son état d'échec. La ligne `evolution*` du tableau n'a plus de sonde (`-`) : l'ancienne
   (`langfuse`) aurait donné « RÉPOND » sur la santé de Langfuse, alors que DSPy + GEPA n'existe pas. La pièce est
   déclarée dans la section « Retraits faits par le dépôt » ; `suivi_pieces.py` la compte et écrit le verdict TROU
   dans etat/pieces_maison_suivi.md (calculé, jamais écrit à la main : charte, règle 0). Le TROU devient un lot.
2. **Sondes.** `l41-litellm-http` est retirée du fichier Gatus écrit à la main (rôle `gatus_preuves`, lecture YAML et
   réécriture sans elle) et remplacée par `modules/l41-agentgateway-http` (51-passerelle.yaml, géré par le dépôt) sur la
   sonde de disponibilité officielle d'agentgateway, `127.0.0.1:15021/healthz/ready` (readinessAddr du lot 4). Les
   sondes de transaction restent où elles sont (elles visent déjà 5798). Un 429 se lit désormais :
   - `garde_ghost.py` (chaque minute) écrit dans etat/ghost_quota.json `epuise` et une phrase unique,
     « quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET) », heure lue dans la réponse de Ghost (jamais figée) ;
     elle devient la raison de `garde-glm` et de `ghost-quota-semaine` dans Gatus ;
   - toute sonde dont le dernier résultat est un 429 prend cette phrase comme cause dans etat/compte_modules.txt et
     etat/gatus_rouges.txt (lus par Hermes). Un 429 sans quota épuisé est dit tel quel (« autre limite »), pas masqué.
   Les sondes restent ROUGES : GLM ne répond pas pendant ce temps, c'est vrai. Elles ne disent plus « panne ».
3. **litellm-glm.service désactivé** par `modules_retires` (inventory/hosts.yml). Nouveau : `modules_retires_remplacants`
   relie l'unité retirée à son remplaçant officiel (`agentgateway.service`), démarré à chaque passage et relancé au
   moment où le retrait libère le port. Remplaçant introuvable = message TROU, sans arrêter le passage.

## Conséquences

- Positif : plus d'unité en échec sans programme ; plus de sonde LiteLLM ; un quota épuisé n'est plus annoncé comme
  une panne ; tout retrait par ce dépôt porte son remplaçant ou son TROU.
- Négatif : le fichier Gatus écrit à la main perd ses commentaires à la réécriture (version d'avant dans l'historique
  git de ~/empire-ia). L'interface de Gatus montre toujours la condition brute « [STATUS] (429) == 200 » pour les sondes
  HTTP : Gatus n'a pas de texte libre pour elles ; la phrase claire est dans les sondes poussées et les relevés.
- À vérifier au premier passage : que 15021 répond bien (sinon l41-agentgateway-http rouge, cause à lire dans
  gatus_rouges.txt) et que le nom exact des sondes GLM correspond (la traduction du 429 ne dépend pas du nom).

## Options écartées

- Brancher evolution-traits sur le venv `self-evolution` (NousResearch/hermes-agent-self-evolution, registre 188) :
  NON MESURÉ, mission différente (compétences de Hermes, pas les traits), appels GLM payants pendant un quota épuisé ;
  demande un oui d'Ocyan.
- Mettre les sondes GLM au vert pendant le quota : mentirait sur le travail fait (charte).
- Masquer (`systemctl mask`) litellm-glm : impossible pour une unité dont le fichier est dans ~/.config/systemd/user.
