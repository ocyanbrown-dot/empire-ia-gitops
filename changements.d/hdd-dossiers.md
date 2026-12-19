### Intégration : SSD de la tour libéré, trois dossiers déplacés vers le disque dur (FOCUS point 3)

## 19/12 06:40Z : session Claude, déplacement SSD vers /mnt/hdd (oui écrit d'Ocyan 19/12 06:14Z)

Ocyan 19/12 06:14Z : « Parfait pour le déplacement de sauvegarde SSD de 30 Go. Je dis oui. Et parfait pour
l'environnement Python ». SSD de la tour à 96 % (4,5 Go libres le 19/12 01:03 ET, +1,5 point par heure,
etat/machine_tour.txt), /mnt/hdd à 1,7 To libres. FOCUS point 3 : la tour porte sa part du travail sans disque plein.

- Nouveau rôle roles/hdd_deplacement, play « Tour, rôles liés au VPS » (tour seulement : /mnt/hdd est un disque de la
  tour), étiquette hdd. Pas un service ni un job Nomad : une copie de données faite une fois par Ansible.
- Dossiers : /home/godadmin/sauvegarde-ssd, /home/godadmin/laya/venv, /home/godadmin/.cache/huggingface vers
  /mnt/hdd/depuis-ssd/{sauvegarde-ssd,laya-venv,cache-huggingface}, chemins complets écrits en toutes lettres.
- Pour chacun : rsync -aHAX --numeric-ids --no-inc-recursive (paquet officiel d'Ubuntu), vérification par rsync
  --checksum à blanc (zéro ligne) et mêmes comptes des deux côtés, puis seulement retrait de l'original et lien
  symbolique à l'ancien chemin vers la copie (le venv garde ses chemins absolus, ~/.cache/huggingface reste lu).
- Gardes : HOME = /home/godadmin, source sous la maison et jamais elle, copie sous /mnt/hdd/depuis-ssd, disque dur
  monté, place de la source + 20 Go, aucun fichier d'un autre compte ni illisible, aucun processus de godadmin dans le
  dossier (relu juste avant le retrait). Processus trouvé = copie faite, original gardé, play rejoué au passage
  suivant ; blocage durable = rôle rouge avec la raison, rien retiré.
- Durée : chaque copie ou vérification coupée à 900 s (timeout de coreutils, sous task_timeout 1200 s), nouveau dossier
  commencé seulement avant 900 s passées dans le rôle ; une copie coupée garde ses fichiers finis et reprend au
  passage suivant (play rejoué, pas rouge).
- Passage root (gitops_racine) : rsync installé et /mnt/hdd/depuis-ssd créé au propriétaire godadmin, seulement si
  /mnt/hdd est monté ; le passage utilisateur attend ce dossier (play rejoué, pas rouge).
- Preuve : ~/.local/state/empire-ia/hdd_deplacement.txt sur la tour, recopié dans etat/hdd_deplacement.txt du VPS
  (date, octets copiés, résultat de la vérification, original retiré oui ou non, df -h / après).
- restic inchangé : sauvegarde-ssd, le venv et le cache n'étaient pas dans sa liste (le venv est exclu) ; les ajouter
  enverrait 30 Go de plus au VPS, qui a 13 Go libres.
- Erreurs connues : docs/erreurs_connues/hdd_deplacement.md (rsync #1177, #1191, #1217, #445, #582, #1080).
- Molecule : lot « disque » (dossiers jetables, lien physique, lien de venv, idempotence, verify du résultat).
