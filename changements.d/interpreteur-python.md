## Intégration : interpréteur Python fixé pour vps et tour

- Cause du code 4 du passage rapide de 00:31 ET (18/12) : maillage_preuve délègue à la tour dans une boucle ; l'interpréteur découvert sur le VPS (/usr/bin/python3.12) a été réutilisé pour la tour, qui ne l'a pas (hôte injoignable).
- host_vars/vps.yml et host_vars/tour.yml : `ansible_python_interpreter: /usr/bin/python3` (réglage documenté d'Ansible), plus aucune découverte.
