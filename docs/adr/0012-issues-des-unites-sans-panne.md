# 12. Cinq unités en échec sans panne : sentinelle R1 alignée sur agentgateway, issues déclarées

- Statut : accepté
- Date : 17/12/2026
- Revoir le : 21/12/2026 07:00 ET (après le reset Ghost : la ligne 73b doit repasser seule en succès ou en vrai échec)
- Décideurs : Ocyan (ADR 0009 agentgateway, 16/12 00:04 et 16:25 ; Mem0 retiré 15/12 21:24 ; pas de LLM sur la tour
  15/12 21:21 ; chaîne Reel obsolète 17/12 16:21 ; FOCUS 17/12 15:22)
- Focus servi : point 5 (zéro maison sans TROU) et point 4 (charte : une unité ne ment ni dans un sens ni dans l'autre)

## Contexte et problème

Cinq unités systemd --user du VPS sont « failed » alors qu'aucune ne montre un travail attendu et absent :

1. `porte-sentinelle.service` : R1 code 1, 4 fuites. Trois viennent de `providers.ghost`, `ghost-tos` et `gratuit` de
   ~/.hermes/config.yaml, qui visent agentgateway (127.0.0.1:5798, ADR 0009) ; R1 n'admet que la porte (5799). La
   quatrième vient de `model.provider` : un fournisseur nommé (« ghost », ou l'abonnement Claude intégré) sans
   `base_url` est lu comme un appel direct, même quand son entrée de `providers` ou ~/.hermes/.env l'envoie à la porte.
2. `lot-1-10-pointer` et `lot-21-30-pointer` : ECHEC `l02-memoire-mem0` (Mem0 retiré le 15/12, remplacé par Honcho),
   `l05-montage-mpt` (montage des Reels, chaîne déclarée obsolète) et `honcho-ollama` sur la tour (LLM de la tour retiré).
3. `branchements-sonde` : la ligne 73b (trace mining) appelle GLM ; quota hebdo Ghost à 100 % jusqu'au 21/12.
4. `coeur-veille` : exit 3 quand la file est vide et que tous les candidats sont déjà faits : « rien à lancer ».

## Décision

Rôle `issues_unites` (play VPS du lot 9b, isolé par block/rescue). Aucune unité n'est retirée, aucun script de
~/empire-ia/vole n'est modifié, rien de la chaîne Reel n'est réparé.

1. **Sentinelle gardée, R1 aligné sur l'ADR 0009** (pas de retrait : le remplaçant désigné, Gatus + ntfy, n'a aucune
   sonde qui vérifie le contournement de la porte ; le retirer laisserait un TROU). `passerelle_r1.py` est posé à côté
   du test et R1 l'appelle (trois remplacements exacts, vérifiés par un assert : si le test change de forme, le rôle
   est rouge). Une URL vers 5798 est admise SEULEMENT si la config d'agentgateway ne sort que vers la porte : aucun
   hôte distant, aucun hôte en variable, aucun backend IA sans hôte écrit, au moins une sortie vers 5799. Sinon la
   ligne FUITE reste. `model.provider` est admis s'il nomme une entrée de `providers` (son URL est vérifiée juste
   au-dessus) ou, pour l'abonnement Claude intégré, si ~/.hermes/.env pose `ANTHROPIC_BASE_URL = <porte>/claude`
   (CONTRAT § 11).
2. **Enveloppe `issue_unite.py`** posée par surcharge systemd (`50-issue-gitops.conf`) : la commande d'origine tourne
   telle quelle, sa sortie va intacte au journal ; seule l'issue est lue après coup, selon config/issues_unites.json :
   - lots : chaque ECHEC doit viser un module déclaré. Retiré : rendu succès SEULEMENT si les sondes Gatus de son
     remplaçant sont vertes à l'instant (Mem0 -> `l23-honcho-http` ; honcho-ollama -> `l23-honcho-http` et
     `l41-agentgateway-http`) ; sonde rouge ou Gatus injoignable = « TROU » écrit et échec gardé. Hors focus
     (`l05-montage-mpt`) : la chaîne Reel n'est plus contrôlée, son verdict reste une donnée.
   - branchements-sonde : rendu 75 (EX_TEMPFAIL, `SuccessExitStatus=75`) SEULEMENT si toutes les lignes en échec
     dépendent de GLM (`73b`) ET etat/ghost_quota.json, écrit il y a moins de 15 min par garde_ghost.py, dit `epuise`.
     Après le reset, une ligne 73b en échec redevient un échec.
   - coeur-veille : exit 3 rendu 0 SEULEMENT si aucun lancement en échec n'a été écrit dans etat/coeur_veille.jsonl
     pendant ce passage ; un lancement raté reste un échec.
   Chaque passage écrit son issue dans etat/issues_unites.json (code d'origine, code rendu, raison, ECHEC vus).
3. **Preuve** : après application, les unités encore « failed » sont relancées une fois (`start --no-block`) ; jamais
   de `reset-failed`. L'absence dans `systemctl --user --failed` vient d'un vrai passage avec la nouvelle règle.

## Conséquences

- Positif : une unité « failed » redevient une panne. Quota, retrait avec remplaçant vert et « rien à lancer » sont
  écrits avec leur raison au lieu d'être des échecs ; aucun d'eux ne devient « EN SERVICE » (charte, règle 0).
- Négatif : R1 est modifié sur place par Ansible (le test vit dans ~/empire-ia/porte, hors de ce dépôt). Une ligne
  ECHEC dont le texte ne contient pas la clé déclarée reste un échec (échec fermé, à compléter si besoin).
- Non vérifié depuis le dépôt (pas d'accès au VPS) : la forme exacte de config_prod.yaml d'agentgateway, le nom exact
  de la ligne ECHEC de honcho-ollama, et que l'abonnement Claude de Hermes lit bien ANTHROPIC_BASE_URL. Chacun échoue
  fermé : au pire l'unité reste « failed » avec une raison lisible (ligne AVERT de R1 ou TROU).

## Options écartées

- `SuccessExitStatus=1 3 4` sur les unités : masquerait aussi les vraies pannes.
- Retirer la sentinelle : son remplaçant désigné (Gatus + ntfy) ne vérifie pas le contournement de la porte.
- Remettre les providers de Hermes sur 5799 : contournerait agentgateway (ADR 0009).
- `reset-failed` après application : effacerait l'échec sans preuve.
