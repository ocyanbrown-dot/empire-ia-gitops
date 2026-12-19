### Intégration : sauvegarde-ssd déplacé par le passage root (fichier d'un autre compte, 19/12 07:19Z)

## 19/12 : session Claude, passage root du déplacement SSD vers /mnt/hdd (oui écrit d'Ocyan 19/12 06:14Z)

Résultat lu sur la tour à 07:19:12Z (etat/hdd_deplacement.txt) : laya/venv et ~/.cache/huggingface déplacés et
vérifiés ; /home/godadmin/sauvegarde-ssd (environ 30 Go) BLOQUÉ : « fichier d'un autre compte ou illisible :
.../projects/empire-quarantaine/empire-ia-ghost-20261205/Empire IA - Ghost (rien copié, rien retiré) ». Le passage
utilisateur (godadmin) ne peut ni copier ce fichier avec son propriétaire ni le retirer. SSD de la tour à 89 %.
FOCUS point 3 : la tour porte sa part du travail sans disque plein.

- Passage root (gitops_racine, --tags root, tour seulement) : nouveau tasks/racine_deplacer.yml, inclus par
  tasks/racine.yml pour chaque entrée de la liste. Root ne prend que les dossiers où le find du passage utilisateur,
  joué sous godadmin (runuser), trouve un fichier qu'il ne peut pas lire ou retirer ; les autres restent au passage
  utilisateur (jamais deux copies du même dossier). Déjà un lien vers sa copie = rien (laya/venv et le cache
  huggingface ne sont pas touchés).
- Mêmes garanties que le passage utilisateur : chemins complets littéraux (source sous /home/godadmin, jamais
  /home/godadmin, copie sous /mnt/hdd/depuis-ssd, /mnt/hdd monté par findmnt), place de la source + 20 Go, rsync
  -aHAX --numeric-ids --no-inc-recursive --delete en root (propriétaires gardés), vérification rsync -aHAXn --checksum
  --itemize-changes --delete à zéro ligne plus mêmes entrées et octets, /proc relu juste avant le retrait (en root,
  tous les comptes), retrait de l'original par son chemin littéral, lien symbolique au propriétaire godadmin. Ni chown
  ni chmod des données. Copie coupée à 900 s (nice 19, ionice classe 2 niveau 7), reprise au passage root suivant.
- Preuve : /var/lib/empire-ia/hdd_deplacement_racine.txt (root, 0644, même format), joint par le passage utilisateur
  à etat/hdd_deplacement.txt du VPS sous « == journal du passage root ».
- Passage utilisateur : un dossier avec un fichier d'un autre compte passe en état « racine » (laissé au passage
  root), écrit une fois dans le journal, plus rouge ; le play rejoue jusqu'au lien posé, pour recopier la preuve.
- Erreurs connues : docs/erreurs_connues/hdd_deplacement.md (ligne 6 révisée, lignes 10 à 12, panne du 19/12 07:19Z).
- Molecule (lot disque) : un fichier de root 0600 dans la sauvegarde d'essai, déplacé par le passage root avec son
  propriétaire, original retiré, lien au compte du runner.
