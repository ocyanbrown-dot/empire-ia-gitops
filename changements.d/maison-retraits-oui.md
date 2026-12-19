### Pièces maison : fichier du 2e worker Prefect et ligne Phoenix des pointeurs retirés (oui d'Ocyan)

- FOCUS point 5 (zéro maison, jamais retiré sans suite). Issue #19, issue #217.
- Ocyan 19/12 07:04Z : « Donc, oui, pour les fichiers du deuxième worker. Oui, pour la ligne qui vérifie Phoenix. »
- Le rôle modules_retires retire le fichier d'unité prefect-worker-claude-tache.service (remplacé par le job Nomad
  prefect-worker) et la ligne l09-trace-phoenix de vole/lot-1-10/pointer.sh (module officiel replace d'Ansible ;
  Langfuse remplace Phoenix). Réversible par l'historique Git.
