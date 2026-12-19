# Erreurs connues : rôle modules_retires (modules systemd_service, file et replace d'ansible-core)

Base d'erreurs connues, [R-15]. Écrite le 19/12 07:15Z (issue #19, chantier zéro maison) avant d'ajouter le retrait
d'une ligne de pièce maison (module ansible.builtin.replace) et du fichier d'unité de prefect-worker-claude-tache.
Sources lues : doc des modules ansible.builtin.replace et ansible.builtin.file, roles/modules_retires/tasks/main.yml,
ADR 0011 (retrait du fichier d'une unité dont le programme n'existe plus), ~/empire-ia/vole/lot-1-10/pointer.sh (19/12).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | systemd_service échoue sur une unité introuvable et arrête tout le passage | l'unité a déjà été retirée (fichier absent) | ansible-core 2.x | oui : le fichier de prefect-worker-claude-tache.service part, l'unité devient « not-found » au passage suivant | 3 | 5 | 1 | l'état de chargement est lu d'abord ; seules les unités connues de systemd sont arrêtées (déjà dans le rôle) | tests/test_retraits_oui_19dec.py | notre installation (17/12, mem0-memoire.service) |
| 2 | replace échoue si le fichier n'existe pas (« Path does not exist ») | pièce déjà supprimée ou machine sans ce dossier | ansible-core 2.x | oui sur une machine sans ~/empire-ia/vole | 1 | 3 | 1 | failed_when: false : absence = rien à retirer | tests/test_retraits_oui_19dec.py | doc ansible.builtin.replace |
| 3 | Motif trop large qui casse la syntaxe du script | une expression régulière qui prend la virgule ou l'accolade voisine | toutes | oui : NOMS est un dict Python sur une ligne | 3 | 2 | 2 | le motif prend l'espace devant et la virgule de sa seule entrée ; le test applique le motif sur la vraie ligne et vérifie le dict qui reste | tests/test_retraits_oui_19dec.py | notre installation |
| 4 | Le fichier d'unité retiré revient au passage suivant | un autre rôle ou bloc le reposerait | notre installation | non : prefect-worker-claude-tache.service n'est posé par aucun rôle du dépôt (hors dépôt, issue #217) | 2 | 1 | 2 | aucun | relecture du passage (etat/pieces_maison.md) | notre installation |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
