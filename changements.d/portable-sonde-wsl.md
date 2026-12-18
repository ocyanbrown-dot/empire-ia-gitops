## Intégration : relevé du portable avant d'en faire un contrôleur d'Ansible

Ocyan (18/12 03:34Z) veut que son portable, branché et au meilleur processeur, prenne une part du calcul des
passages. Ansible ne tourne pas nativement sous Windows (il faut WSL2). Un play en lecture seule relève une fois,
par la connexion SSH déjà posée, l'état de WSL2, de la virtualisation, des droits, du processeur et du secteur, dans
etat/portable_wsl.txt. Rien n'est changé sur le portable.
