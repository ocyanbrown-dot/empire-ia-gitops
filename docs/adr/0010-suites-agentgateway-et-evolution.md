---
status: accepté
date: 2026-12-17
decideurs: Ocyan (lot demandé le 17/12), rédigé par Claude
revoir_le: 2026-12-21
---

# ADR 0010 : suites de zéro maison et d'agentgateway (evolution-traits, sonde l41, quota Ghost, litellm-glm)

Numérotation : suite des ADR de `~/empire-ia/docs/adr` (0009 = agentgateway remplace LiteLLM). Premier ADR rangé
dans le dépôt GitOps ; si un 0010 existe déjà côté VPS, celui-ci prend le numéro libre suivant.

Focus servi : point 5 (zéro maison, jamais retiré sans suite), et point 4 (une panne ne s'annonce qu'avec la preuve
mesurée).

## Contexte et problème

1. Le commit e13a8006 de `~/empire-ia` (lot zéro maison) a supprimé `scripts/evolution.py`. L'unité utilisateur
   `evolution-traits.service` et sa minuterie sont restées : chaque passage échoue (code 2, fichier absent). La pièce
   n'apparaît pas forcément dans l'inventaire `etat/pieces_maison.md`, donc le suivi ne pouvait pas dire si elle avait
   été remplacée.
2. `127.0.0.1:5798` est agentgateway depuis l'ADR 0009. La sonde Gatus `l41-litellm-http` vise encore LiteLLM.
3. Quand l'allocation hebdomadaire de Ghost est vide, Ghost répond 429 et les sondes `transaction-glm`,
   `repli-quota-glm` et `garde-glm` sont rouges sans cause lisible (« condition fausse »). Ça ressemble à une panne de la
   passerelle, alors que c'est un quota.
4. `litellm-glm.service` existe encore et peut reprendre le port 5798 au démarrage, avant agentgateway.

## Options envisagées pour evolution-traits

- A. Rebrancher l'unité sur le remplaçant désigné dans docs/PIECES_MAISON.md (DSPy + GEPA sur les jeux de données
  Langfuse, registre 261). Impossible aujourd'hui : DSPy + GEPA est DÉCIDÉ (fiche vide, aucune sonde, rien
  d'installé). Une unité branchée sur un programme absent échouerait de la même façon.
- B. Retirer l'unité par Ansible et garder la pièce suivie comme TROU tant que DSPy + GEPA n'est pas EN SERVICE.
- C. Remettre `evolution.py`. Refusé : pièce maison (« RIEN DE HOMEMADE », 17/12 01:23).

## Décision

1. **Option B.** `evolution-traits.timer` et `.service` sont arrêtés, désactivés, retirés du disque, et leur échec est
   effacé (`reset-failed`) par le rôle `modules_retires` (nouvelle liste `modules_retires_fichiers_utilisateur`).
   La pièce est déclarée dans la section « Pièces retirées hors inventaire » de docs/PIECES_MAISON.md ;
   `suivi_pieces.py` la compte comme pièce qui tournait et **calcule** son verdict (aucun TROU écrit à la main,
   charte règle 0). La sonde de son remplaçant passe de `langfuse` à `dspy` : Langfuse qui répond ne prouve pas que les
   consignes s'améliorent. Verdict attendu : TROU, jusqu'à ce que DSPy + GEPA ait sa fiche et sa sonde. Ce TROU
   devient un lot (FOCUS point 5).
2. **Sonde l41.** Le rôle `gatus_preuves` réécrit `l41-litellm-http` en `l41-agentgateway-http` :
   `GET 127.0.0.1:5798/v1/models`, verte si la réponse est 200 et liste `glm-5-3-flash-uncensored`. Aucune inférence,
   donc elle reste verte quand le quota est vide : elle dit RÉPOND pour la passerelle, pas EN SERVICE. Le nom contient
   `agentgateway`, la clé de sonde du module 169 du registre. Une ligne qui n'a pas la forme attendue n'est pas
   devinée : elle est signalée dans le journal d'Ansible.
3. **Quota épuisé ≠ panne.** `garde_ghost.py` (chaque minute) lit le refus 429 de Ghost (sur `/ghost/v1/usage` ou dans
   le journal de la porte depuis moins de 15 min) et la semaine lue. Il calcule le message
   « quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET) » : le code est celui lu, la date de reset celle que Ghost
   donne, convertie à l'heure de l'Est. Rien n'est écrit en dur ; sans date lue, le message dit « reset non lu ».
   Un 429 n'est dit « hebdo » que si la semaine lue est à 95 % ou plus, ou si le refus le dit.
   - `garde-glm` et `ghost-quota-semaine` sont poussées avec ce message comme raison.
   - `transaction-glm` et `repli-quota-glm` sont des sondes HTTP de Gatus : leur texte ne peut pas être changé de
     l'extérieur. `compte_modules.py` met le message en tête de leur cause dans `etat/compte_modules.txt` (lu par
     Hermes), suivi de la condition réellement en échec (ex. `[STATUS] (429) == 200`).
   - Les sondes restent **rouges** : le travail GLM ne se fait pas. Seule la cause change.
4. **litellm-glm.service** est arrêté et désactivé par `modules_retires` (VPS). Ses fichiers restent sur disque
   (retour possible : `amorcage/retour_litellm.sh`).

## Conséquences

- Plus d'échec répété d'evolution-traits ; le trou laissé par evolution.py reste visible dans
  `etat/pieces_maison_suivi.md` au lieu de disparaître avec l'unité.
- Le port 5798 ne peut plus être pris par LiteLLM au démarrage.
- Hermes lit « quota Ghost hebdo épuisé (…) » au lieu d'un rouge sans cause, et ne l'annonce pas comme une panne.
- Le registre (docs/SLO_MODULES.json, module 23 « LiteLLM proxy ») n'est pas modifié ici : il perd simplement sa sonde
  et reste au niveau prouvé le plus haut que le vérificateur calcule.

## Preuves à lire après le premier passage d'ansible-pull

- `systemctl --user list-units 'evolution-traits*' --all` vide ; `systemctl --user is-enabled litellm-glm.service`
  = disabled.
- `etat/pieces_maison_suivi.md` : ligne `~/empire-ia/scripts/evolution.py` avec son verdict calculé.
- Gatus : `l41-agentgateway-http` présente, `l41-litellm-http` absente.
- `etat/ghost_quota.json` : champs `epuise` et `message` ; `etat/compte_modules.txt` : cause des rouges GLM.
