# Erreurs connues : rôle gatus_preuves

Base d'erreurs connues, [R-15]. Écrite le 19/12 05:45Z (issue #21) en retirant trois sondes de pièces retirées. Sources :
etat/gatus_rouges.txt (19/12 00:26 ET), issue #153 (sondes orphelines), documentation de Gatus (endpoints, conditions).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Sonde d'une pièce retirée laissée rouge, comptée comme panne | une unité retirée garde sa sonde dans un fichier Gatus écrit à la main | notre installation | oui : 3 sondes le 19/12 | 2 | 4 | 2 | gatus_sondes_retirees, seulement avec une décision écrite au dépôt | tests/test_sondes_orphelines.py | etat/gatus_rouges.txt, issue #153 |
| 2 | Battement poussé vers le mauvais groupe (404) | le pointeur envoie toujours vers battements_<nom>, une sonde d'un autre groupe ne reçoit rien | notre installation | oui : chaine/squelette, gitops/derive-empire-ia (à confirmer) | 3 | 3 | 3 | à poser : sonde dans le groupe battements, ou un publieur qui prend le groupe (#117) | à écrire | issues #35 et #117 |
| 3 | Sonde de l'API GitHub rouge sans panne (403 rate limit) | l'API REST de GitHub sans jeton permet 60 appels par heure par adresse IP | toutes | oui : 4 sondes de 56-modules.yaml lisent l'API sans jeton depuis le VPS | 2 | 2 | 2 | 4 sondes toutes les 15 min = 16 appels par heure, sous la limite | tests/test_sondes_modules_lot1.py (intervalle 15m) | docs.github.com, « Rate limits for the REST API » |
| 4 | Sonde de workflow rouge pendant une passe en cours | le dernier passage de main n'a pas encore de conclusion tant qu'il tourne | toutes | oui : 56-modules.yaml | 2 | 4 | 1 | filtre status=completed : seule la dernière passe finie compte | tests/test_sondes_modules_lot1.py (status=completed) | API GitHub, check-runs lu le 19/12 09:10Z en cours (conclusion vide) |
