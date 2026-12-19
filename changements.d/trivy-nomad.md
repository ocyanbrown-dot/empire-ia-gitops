### Intégration : Trivy (114) scanne chaque machine Linux, placé par Nomad, résultat dans etat/trivy.txt (FOCUS point 3)

- Module 114 Trivy (aquasecurity/trivy 0.77.0, officiel), DÉCIDÉ au registre. FOCUS point 3 (l'eau) et [R-18] : le
  travail est un job Nomad, aucune unité systemd ni machine imposée.
- nomad/jobs/trivy.nomad.hcl : sysbatch périodique, chaque jour à 04:15 America/Toronto, prohibit_overlap, priorité 20.
  « trivy rootfs / » sur chaque client Linux (tour, VPS) : paquets d'Ubuntu, venvs Python, node_modules, binaires Go et
  Rust ; failles HIGH et CRITICAL, rapport JSON dans alloc/data/trivy.json. Binaire de la page des versions, vérifié
  par Nomad avec trivy_<version>_checksums.txt de la même version (somme « file: » de go-getter, suit Renovate).
  Cache persistant /home/godadmin/.cache/trivy (base des failles téléchargée une fois par jour au plus).
- Plafonds [F-18] : GOMAXPROCS 1 et --parallel 1 (un cœur au plus), mémoire 512 Mo (2 Go au plus, memory.max posé par
  Nomad). Sur le VPS (2 cœurs) un cœur fait 50 % pendant les quelques minutes du scan, à l'heure creuse ; remède écrit
  dans le job si etat/eau.txt le montre.
- Portable écarté, raison écrite sur la contrainte ([F-25]) : Trivy ne couvre aucun paquet du système Windows, et
  chaque exécution y ouvrirait une allocation raw_exec exposée aux pannes 5 à 7 de docs/erreurs_connues/nomad.md.
- site.yml, premier play : allocations du job lues par l'API de Nomad, rapport de la dernière allocation finie de chaque
  machine lu par /v1/client/fs/cat, résumé en Jinja dans etat/trivy.txt (heure du scan, CRITICAL, HIGH, 15 premières
  failles avec version corrigée). Délai et failed_when false sur chaque lecture ; ignore_errors sur la copie (une
  erreur de modèle ne peut pas arrêter le passage, any_errors_fatal). Aucun script ajouté.
- docs/erreurs_connues/trivy.md ([R-15]), tests/test_trivy_nomad.py (rouge sur main, vert ici).
- Pas encore couvert : les images Docker (aucune commande officielle « toutes les images locales »), écrit en ligne 11
  des pannes connues. Statut au registre inchangé (DÉCIDÉ) : le niveau suit la charte, après un vrai scan lu.
