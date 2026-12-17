# FOCUS d'Empire IA (Ocyan, 17/12 15:22)

[F-00] Ces six points passent avant tout le reste, dans cet ordre. Un lot qui ne sert aucun d'eux attend.

1. [F-01] **Hermes reste sur le VPS.** Son cerveau est un seul processus permanent sur le VPS. Seules ses tâches de dépôt
   partent dans le cloud d'Anthropic (claude --cloud).
2. [F-02] **Squelette au maximum.** Le moins d'appels de modèle possible : tout appel qui revient devient du code (tâche Hermes
   --no-agent, filtre de réveil, cache Prefect INPUTS). Mesure : etat/squelette.txt.
3. [F-03] **L'eau et le cloud d'Anthropic.** Chaque machine porte la même part de sa capacité ; le travail des agents part dans
   le cloud d'Anthropic. Mesure : etat/eau.txt, VPS sous 25 %.
4. [F-04] **La charte des statuts comprise et appliquée par tous** (docs/CHARTE_STATUTS.md). Personne ne dit « en service »
   sans la preuve de niveau 5, au format « module : NIVEAU (chiffre, heure) ».
5. [F-05] **Zéro maison, mais jamais retiré sans suite.** Chaque pièce maison retirée est remplacée par son module officiel EN
   SERVICE. Les TROUs laissés par zéro maison et les modules arrêtés par erreur passent en premier.
6. [F-06] **Chapitre terminé = TOUS les modules EN SERVICE selon la charte.** Mesure : etat/vrai_compte.txt.

Règles de travail qui vont avec :
- [F-07] Ne lancer en parallèle que les lots qui ne demandent aucune étape à Ocyan (sudo, clic OAuth, création de compte).
  Un lot qui en demande une attend, et Ocyan est prévenu avant.
- [F-08] Ne pas perdre le focus : chaque lot dit en une ligne lequel des six points il sert.
- [F-09] Quand Ocyan dit « rappelle-toi », la ligne va dans docs/RAPPELS.md par commit (chargé par Hermes), jamais dans la
  seule mémoire d'une conversation, qui se compresse.
- [F-10] Aucune panne ni perte annoncée à Ocyan sans preuve mesurée du travail manquant (sonde rouge, ou fichier daté qui
  montre le travail attendu et absent). L'arrêt d'une pièce n'est pas une preuve : il faut d'abord vérifier si un
  autre module fait ce travail et si ce travail est attendu en ce moment. Ocyan 17/12 16:09 : « je ne publie même plus
  de vidéos depuis presque 2 semaines… eversell n'est pas brisé » (un TROU avait été annoncé comme des ventes perdues).
- [F-11] La méthode actuelle de fabrication des Reels est obsolète. Ocyan 17/12 16:21 : « mais t'occupes pas de ça la toi.
  les modules en dormance vont tout savoir quoi faire une fois en place. le procéder d'en ce moment pour les reels est
  obsolète. concentre toi sur le focus ». Aucun lot ne répare ni ne contrôle la chaîne Reel actuelle ; ses verdicts
  restent des données (verdicts_ocyan.jsonl). Ce sont les modules en dormance, une fois EN SERVICE, qui la remplacent.
