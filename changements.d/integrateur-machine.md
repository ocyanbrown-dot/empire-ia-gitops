# Intégration : vol de CPU et disques réels relevés à chaque passage (cause de la lenteur d'ansible-pull)

- Ocyan 17/12 22:55Z : CPU bridé par l'hébergeur et disque presque plein ? Le rôle eau_top écrit maintenant etat/machine_vps.txt et etat/machine_tour.txt : vol de CPU (steal, /proc/stat et journal d'atop sur 1 h), iowait, df et lsblk (disque de 2 To de la tour compris, monté ou non), gros dossiers, et qui écrit etat/disques.json (sonde figée depuis 09:31 ET).
