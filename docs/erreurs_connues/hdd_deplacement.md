# Erreurs connues : rôle hdd_deplacement (RsyncProject/rsync)

Base d'erreurs connues, [R-15]. Écrite le 19/12 06:30Z avant le premier passage sur la tour (oui écrit d'Ocyan
19/12 06:14Z : déplacer sauvegarde-ssd, laya/venv et ~/.cache/huggingface du SSD vers /mnt/hdd). Le rôle copie avec
rsync, vérifie la copie, retire l'original par son chemin complet littéral et pose un lien symbolique à sa place.

- Version figée : rsync du paquet officiel d'Ubuntu de la tour (apt, passage root ; la version lue par
  `rsync --version` est écrite en tête de chaque entrée de etat/hdd_deplacement.txt)
- Lu le : 19/12 01:30 ET, par : session Claude (branche claude/hdd-dossiers)
- Sources lues :
  - issues : `gh api -X GET search/issues -f q='repo:RsyncProject/rsync <termes> is:issue'` avec les termes « xattrs
    hard links », « sparse », « symlink checksum », « acls non-root », « itemize checksum dry-run », « exit code 23 »,
    « delete checksum », « incremental recursion hard-linked », « Filesystem is Full », « sparse append punches hole » ;
    122 résultats, une trentaine de titres lus, 6 issues lues en détail (#582, #1177, #1191, #445, #1080, #1217)
  - doc : rsync(1) (options -a -H -A -X --numeric-ids --no-inc-recursive --checksum --itemize-changes --delete --stats)
  - essai réel : le rôle joué sur des dossiers jetables (lien physique, lien symbolique absolu de venv, fichier d'un
    autre compte, processus dont le dossier courant est dans la source) avant la PR

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | rsync -aH ne finit jamais quand un fichier d'un groupe de liens physiques est illisible | récursion incrémentale (le défaut) qui attend le premier lien du groupe | 3.4.4 à 3.5.2 | oui : -H sur des projets et un venv, rsync lancé sans root | 4 | 2 | 4 | `--no-inc-recursive` (rsync sort alors en code 23) ; avant la copie, un `find` refuse toute source avec un fichier illisible ou d'un autre compte ; délai coupé à hdd_deplacement_delai_s | tests/test_hdd_deplacement.py (--no-inc-recursive, garde des droits) | RsyncProject/rsync #1177, #1191 |
| 2 | Avec --sparse --append, la reprise d'un fichier partiel perce un trou au début de la copie (perte de données) | écriture creuse à la reprise | 3.5.2 | non : ni --sparse ni --append ; une copie coupée est reprise par la comparaison normale puis vérifiée par --checksum | 5 | 1 | 5 | options absentes, écrites dans le commentaire de la tâche de copie | tests/test_hdd_deplacement.py (pas de --sparse ni --append) | RsyncProject/rsync #1217, #799 |
| 3 | Disque de destination plein : rsync continue sans rien écrire et sort comme si tout allait bien | erreurs d'écriture mal remontées | 3.2.x | oui : 39 Go vers /mnt/hdd (1,7 To libres le 19/12) | 4 | 1 | 4 | place de la source plus hdd_deplacement_marge_go (20 Go) exigée avant la copie ; vérification --checksum et comptes avant tout retrait | tests/test_hdd_deplacement.py (vérification avant retrait) | RsyncProject/rsync #445 |
| 4 | --dry-run avec --itemize-changes tait des fichiers dans --log-file | journal de -n incomplet | 3.2.x | non : la vérification lit la sortie standard, pas --log-file ; et compte en plus les entrées et les octets des deux côtés | 4 | 1 | 4 | vérification double (rsync --checksum à blanc, puis find des deux côtés) | tests/test_hdd_deplacement.py (vérification avant retrait) | RsyncProject/rsync #582 |
| 5 | Récepteur sans root : EACCES en entrant dans le dossier qu'il vient de créer | régression de change_dir | 3.5.0 sur FreeBSD | non : Linux, copie locale ; un échec de copie laisse l'original en place | 2 | 1 | 2 | la copie échouée arrête le dossier (tâche en erreur, rien retiré) | essai réel du rôle | RsyncProject/rsync #1080 |
| 6 | Sans root, rsync ne peut pas garder le propriétaire d'un fichier d'un autre compte ni un groupe dont godadmin n'est pas membre : la vérification -a voit une différence à chaque passage | -o et -g demandent root | toutes | possible : fichiers créés par Docker ou root dans sauvegarde-ssd | 3 | 2 | 2 | fichier d'un autre compte = dossier bloqué avant la copie (rien retiré, rôle rouge avec le chemin) ; groupe différent = vérification « NON », original gardé | tests/test_hdd_deplacement.py (garde des droits) | rsync(1), option --owner |
| 7 | Un venv a des chemins absolus (scripts de bin/, pyvenv.cfg) : déplacé, il casse | chemins écrits à la création du venv | toutes | oui : laya/venv | 4 | 5 | 1 | lien symbolique à l'ancien chemin vers la copie ; liens symboliques absolus du venv (bin/python vers /usr/bin/python3) copiés tels quels (-a) | molecule/default/verify.yml (python du venv lancé par l'ancien chemin) | notre déplacement |
| 8 | Un programme écrit dans le dossier entre la vérification et le retrait (perte de ses dernières écritures) | dossier en usage (python du venv, cache huggingface) | toutes | oui : 2 cœurs chargés, Prefect et les flux lisent le venv et le cache | 4 | 2 | 3 | /proc relu juste avant le retrait (dossier courant, exécutable, fichiers ouverts, bibliothèques chargées) : un processus trouvé = original gardé, play rejoué au passage suivant | tests/test_hdd_deplacement.py (relevé des processus) | notre déplacement |
| 9 | Taille des dossiers différente entre SSD et disque dur alors que les fichiers sont identiques | un dossier ext4 garde la taille de son plus grand passé | toutes | oui : comparer du -sb des deux côtés donnerait un faux « NON » | 2 | 4 | 2 | les comptes comparent les octets des fichiers seuls (find ! -type d) et le nombre d'entrées | essai réel du rôle | notre essai |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
