# CHARTE DES STATUTS DE MODULE (v1, 17/12/2026, décidée par Ocyan)

## Règle 0
Personne n'écrit un statut à la main : ni Ocyan, ni Hermes, ni Claude, ni aucun agent.
Le statut est CALCULÉ par le vérificateur. Tout autre statut est faux.

## La fiche obligatoire de chaque module (Backstage catalog-info + objectif au format natif de Sloth)
- raison_d_etre : pourquoi il existe, en une phrase
- mission : « ce module doit faire X »
- question_live : « fait-il X en ce moment même ? »
- type : cadencé | événementiel | garde | secours
- objectif : une phrase
- sli_requete : la requête qui mesure le résultat (PromQL, API Prefect, SQL, mtime + hash)
- slo_seuil : le seuil chiffré (ex. au moins 1 Reel valide par jour ; VPS < 25 % CPU)
- fenetre : la durée sur laquelle on mesure
- verificateur : qui mesure (jamais le module lui-même ni Hermes)
- canari : la fausse entrée ou panne injectée et sa fréquence (obligatoire sauf type cadencé)
- sens_attendu : hausse | baisse | cible
- proprietaire, depend_de

Sans fiche complète, un module ne peut pas dépasser RÉPOND.

## Les niveaux
1. DÉCIDÉ : Ocyan a dit oui. Preuve : sa phrase datée (colonne « décidé par »).
2. INSTALLÉ : il est sur le disque, version figée. Preuve : ansible / osquery.
3. DÉMARRÉ : le processus tourne. Preuve : systemd / Nomad.
4. RÉPOND : sa sonde de santé est verte. Il est vivant. Ça ne veut PAS dire qu'il travaille.
5. EN SERVICE : les 4 conditions sont vraies au moment où on lit :
   a. sa fiche est complète, raison d'être et mission claires ;
   b. un vérificateur indépendant mesure son RÉSULTAT (Gatus ou Prometheus de l'extérieur).
      Une preuve vérifie le travail, pas seulement la réponse : une preuve qui vérifie seulement que le module
      répond (statut 200, up, ready, health) prouve RÉPOND, jamais EN SERVICE (règle du 19/12 03:19Z : la preuve
      slo-prometheus restait verte alors que le portable n'avait aucune mesure de CPU) ;
   c. le résultat atteint son objectif chiffré dans la fenêtre en cours ;
   d. garde, secours, événementiel : le canari a été traité de bout en bout dans la fenêtre.
   Réponse à la question live : OUI.

Hors échelle : DÉGRADÉ = il travaille, mais rate son objectif chiffré. Compté à part, jamais comme EN SERVICE.

## Comment tout le monde en parle
Format obligatoire : « <module> : <NIVEAU> (<chiffre mesuré>, <heure de la mesure>) ».
Interdit : dire « en service », « ça marche », « c'est fait », « noté » sans la preuve de niveau 5 verte lue à l'instant.
Si on ne sait pas : dire le niveau prouvé le plus haut, rien de plus.

## Les modules officiels qui appliquent la charte
Backstage (catalogue + Tech Insights scorecards qui bloquent EN SERVICE sans fiche complète, plugin Prometheus qui affiche le OUI/NON live),
Sloth (format natif des objectifs, règles et alertes SLO page et ticket), Prometheus + blackbox_exporter (vérificateur indépendant, canaris),
Gatus (sondes RÉPOND), Alertmanager → ntfy (alerte instantanée à Ocyan sur toute baisse de niveau),
Conftest en CI (refuse un commit qui écrit un statut à la main ou une fiche incomplète).

## Où elle vit (tout le monde la voit)
- docs/CHARTE_STATUTS.md dans le dépôt GitOps (source unique)
- SOUL.md de Hermes, chargé à chaque démarrage
- les fichiers de règles de chaque agent (AGENTS.md / CLAUDE.md)
- page d'accueil de Backstage
- mémoire de Claude Duet
Le registre (docs/REGISTRE_MODULES.md) et etat/vrai_compte.txt sont générés selon cette charte à chaque passage d'ansible-pull.
