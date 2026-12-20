## 20/12 : répartiteur, exports relus quand un client manque (FOCUS point 3)

portable4 refusé par la tour (mount.nfs4 access denied) : /etc/exports.d avait sa ligne, mais exportfs -ra ne
tournait que si ~/travail n'était pas exporté du tout. Relu maintenant dès qu'une adresse de repartiteur_clients manque
au noyau.

- roles/repartiteur/tasks/nfs_serveur.yml : test par client avant exportfs -ra.
