# Erreurs connues : Trivy (aquasecurity/trivy)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher. Trivy tourne comme job Nomad
sysbatch périodique (nomad/jobs/trivy.nomad.hcl) : « trivy rootfs / » chaque jour à 04:15 (America/Toronto) sur chaque
client Linux (tour, VPS), pilote raw_exec, utilisateur godadmin, cache persistant /home/godadmin/.cache/trivy.

- Version figée : 0.77.0 (nomad/jobs/trivy.nomad.hcl, locals.trivy_version, annotation Renovate), publiée le 01/12/2026
- Lu le : 19/12 02:40 ET, par : session GitOps (Claude), sous-tâche Trivy par Nomad
- Sources lues :
  - issues : recherche GitHub (gh api search/issues, repo:aquasecurity/trivy is:issue) sur « rootfs timeout » (8),
    « rootfs memory » (15), « rate limit db » (13), « db download TOOMANYREQUESTS » (1), « cache lock timeout » (4),
    « windows rootfs » (8), « java db download » (35), « rootfs skip-dirs » (8), « context deadline exceeded rootfs »
    (4), « permission denied » (21), « too many open files » (1), « no space left » (5), « checksums » (9),
    « ubuntu 24.04 » depuis le 01/06/2025 (3), « GOMAXPROCS » (1). Titres lus pour toutes ; texte lu pour #2017,
    #6651, #3921, #7938, #10688, #1890, #5595, #8575, #11537, #2788, #4164. Les pannes de Trivy sont souvent
    discutées dans les « discussions » du dépôt, que cette recherche ne voit pas.
  - notes de version : aucune montée encore (première installation en 0.77.0)
  - doc (dépôt aquasecurity/trivy, étiquette v0.77.0) : docs/guide/target/rootfs.md (Performance Optimization),
    docs/guide/configuration/cache.md, docs/guide/coverage/os/ (aucune entrée Windows),
    docs/getting-started/installation.md (Windows : archive zip officielle) ; code lu : pkg/fanal/walker/fs.go
    (erreurs de permission ignorées), pkg/fanal/walker/walk.go (proc, sys, dev sautés par défaut), pkg/flag
    (--parallel, --disable-telemetry, --skip-version-check), goreleaser.yml (noms des archives, checksums.txt)
  - Nomad 2.1.1 : nomad/structs/structs.go accepte une somme « file:<url> » (go-getter v1.8.10, checksum.go :
    ChecksumFromFile lit la ligne de l'archive dans le fichier de sommes)
  - failles connues : sans objet (Trivy est le module qui les cherche)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Trivy tué par le manque de mémoire (OOM) pendant un rootfs | analyse de gros fichiers (jar, archives) en parallèle | 0.27.0 et plus | oui : le VPS a peu de mémoire | 3 | 2 | 2 | memory 512 et memory_max 2048 (Nomad pose memory.max, cgroup v2) ; --parallel 1 ; dossiers lourds sautés (--skip-dirs) | tests/test_trivy_nomad.py (memory_max posé) | #2017 (lue) |
| 2 | Scan arrêté au délai par défaut (5 min) : « context deadline exceeded » | parcours de tout le disque plus long que --timeout | toutes | oui : rootfs / sur un seul cœur | 3 | 4 | 2 | --timeout 45m | tests/test_trivy_nomad.py | #1519, #2509 (titres), doc global_flags (défaut 300 s) |
| 3 | Téléchargement de la base des failles refusé (limite de débit, TOOMANYREQUESTS) | dépôt ghcr.io limité | avant 0.57 ; depuis, mirror.gcr.io par défaut | peu : 3 machines, une fois par jour, cache persistant | 3 | 2 | 3 | cache persistant /home/godadmin/.cache/trivy (la base n'est retéléchargée que périmée), dépôt par défaut gardé (mirror.gcr.io) | l'allocation finit en échec, nommée en tête de etat/trivy.txt | #7938 (lue), #1979 (titre) |
| 4 | « DB error: failed to download vulnerability DB » (mirror.gcr.io injoignable) | réseau ou registre en panne | toutes | oui, rarement | 2 | 2 | 3 | restart attempts 1 après 5 min ; le scan du lendemain reprend | etat/trivy.txt nomme le dernier scan pas fini | #8575 (lue) |
| 5 | Deux Trivy sur le même --cache-dir : « cache may be in use by another process: timeout » | verrou BoltDB du cache (5 s) | toutes | non tant qu'un seul Trivy tourne par machine : prohibit_overlap, sysbatch (une allocation par machine) ; à surveiller si un autre module lance Trivy avec ce cache | 3 | 1 | 3 | prohibit_overlap = true | tests/test_trivy_nomad.py | #10688 (lue), #650 (titre) |
| 6 | « too many open files » pendant un rootfs / | limite de descripteurs du processus | 0.24 (Ubuntu 18.04) | peu : l'agent Nomad tourne sous systemd avec une limite haute, --parallel 1 | 2 | 1 | 3 | --parallel 1 | à écrire | #1890 (lue) |
| 7 | rootfs échoue au hasard sur des dossiers de jar (« mapfs write error ») | régression 0.38.0 | 0.38.0, corrigée | non : corrigée depuis longtemps | 2 | 1 | 3 | aucun | sans objet | #3921 (lue) |
| 8 | Dossiers sautés à tort ou pas sautés : correspondance de --skip-dirs relative | --skip-dirs comparé au chemin relatif à la racine du scan | ouverte | oui : nos --skip-dirs sont absolus sous « / » ; walker.BuildSkipPaths les rend relatifs à « / » (lu dans le code) | 2 | 2 | 3 | chemins absolus seulement, motifs doublestar (/home/*/.cache) | à écrire | #6651 (lue) |
| 9 | Aucune faille du système signalée sur une version d'Ubuntu en fin de vie (« no longer supported ») | Trivy n'analyse plus les paquets d'un système sans mises à jour de sécurité | toutes | non aujourd'hui (Ubuntu 24.04) ; oui le jour où la tour ou le VPS dépasse sa fin de vie | 3 | 1 | 4 | aucun : l'avertissement est dans le journal de l'allocation | à écrire | #4164 (lue) |
| 10 | Windows : aucun paquet du système analysé | la doc de couverture n'a aucune entrée Windows | toutes | oui, d'où le portable écarté (contrainte kernel.name = linux, raison dans le job) | 2 | 5 | 1 | portable écarté, écrit dans le job | tests/test_trivy_nomad.py (chaque contrainte a sa raison) | docs/guide/coverage/os (lu) |
| 11 | Images Docker non scannées | le scan tourne sous godadmin, /var/lib/docker est illisible et sauté ; Trivy n'a aucune commande « toutes les images locales » (une image par commande trivy image) | toutes | oui : trou de couverture connu, écrit dans etat/trivy.txt par absence | 3 | 5 | 1 | aucun encore : à couvrir par un module officiel (voir le rapport de la PR) | à écrire | doc target/container_image.md |
| 12 | Somme de l'archive : la montée de version de Renovate change l'archive mais pas une somme écrite à la main | somme figée | notre job | non : la somme est lue par Nomad dans trivy_<version>_checksums.txt de la même version (forme « file: » de go-getter) | 4 | 1 | 2 | checksum = "file:…_checksums.txt" | tests/test_trivy_nomad.py | go-getter checksum.go (lu) ; #11537 (lue : le script get.trivy.dev, jamais utilisé ici) |
| 13 | Le scan dépasse le plafond du VPS ([F-18], 30 %) pendant qu'il tourne | un cœur entier sur 2 = 50 % | notre job | oui, quelques minutes à 04:15 ET | 3 | 4 | 2 | GOMAXPROCS = 1, --parallel 1, priorité 20, heure creuse ; remède si eau.txt le montre : --pkg-types os sur le VPS (sans parcours du disque, doc rootfs) | etat/eau.txt (lecture en direct) | doc target/rootfs.md (lue) |
| 14 | Données d'usage envoyées à Aqua et avis de version | télémétrie et vérification de version de Trivy | versions récentes | oui sans réglage | 2 | 5 | 1 | --disable-telemetry, --skip-version-check | tests/test_trivy_nomad.py | pkg/flag/scan_flags.go (lu) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 31/12 | #114 retombé 4.5→4.0 + fausse PAGE SloBudgetTrivyInventaire : la fenêtre de fraîcheur de 26 h (≈ la cadence quotidienne du scan) rougit sur UN seul scan de la tour manqué à 04:15 (tâche priorité 20, préemptible sur la tour ~86 % réservée) → âge 26,8 h > 26 h, alors que le scan RÉUSSIT quand il tourne (empire_trivy_rc 0, 1088 composants) | fenêtre d'alarme ≈ cadence : page sur le jitter normal (un scan préempté/manqué, auto-corrigé au suivant), pas sur un vrai échec. Une fenêtre de fraîcheur doit dépasser la cadence + la variance | fenêtre 26 h → 50 h (180000 s) dans slo/trivy.yaml (> 2× la cadence : n'alarme que sur un échec SOUTENU ≥ 2 j sans inventaire frais) ; rien d'affaibli (rc≠0, inventaire vide ou absent alarment toujours) ; contention de fond de la tour = #1010 (right-size) + rééquilibreur |
