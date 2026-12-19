# Erreurs connues : Nomad (hashicorp/nomad)

Base d'erreurs connues (Known Error Database, ITIL 4), [R-15]. Écrite le 18/12 après la panne du portable : elle aurait
dû l'être avant l'installation. Une ligne par panne qui peut nous toucher (serveur et clients Linux : tour et VPS ;
client Windows : portable, agent en tâche planifiée, pilote raw_exec).

- Version figée : 2.1.1 (roles/nomad/defaults/main.yml, roles/portable_windows/defaults/main.yml)
- Lu le : 18/12 19:05 ET, par : session GitOps (Claude)
- Sources lues :
  - issues : recherche GitHub (gh api search/issues) sur hashicorp/nomad : « No default interface found » (5),
    « network interface fingerprinting failed » (9), « windows network_interface » (12), « windows fingerprint
    network » (37), « windows raw_exec » (123), « windows client service » (151), « is:open windows » (80, dont 24 avec
    Windows dans le titre), « windows log_file » (8), « windows drain_on_shutdown » (2). Titres lus pour toutes ;
    texte complet lu pour #26071, #10521 et #28775 (agent neuf : #13430, #20068, #11939, #10086, #10332, #16922, #23937, #11659,
    voir /mnt/project-files/audit-modules/prevention_pannes_connues.md). Les lignes « titre seulement » sont à confirmer par la lecture de l'issue.
  - notes de version : pas encore lues de 2.1.1 à la dernière (à faire avant la prochaine montée de version)
  - doc : client.network_interface (go-sockaddr), bind_addr

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Agent client Windows sort en code 1 : « fingerprinting failed: … No default interface found with matching IP » | sans network_interface, l'empreinte réseau cherche l'interface de la route par défaut ; l'adresse liée (maillage) n'y est pas | toutes, Windows (reproduit en 1.10.1) | oui : vécu le 18/12 18:53 sur le portable | 5 | 5 | 2 | client.network_interface en go-sockaddr sur 100.64.0.0/10 (PR 202) | tests/test_portable_interface_reseau.py | #5298, #26071 (lue) |
| 2 | network_interface en go-sockaddr refusé (« route ip+net: no such network interface ») | modèle qui rend une adresse au lieu d'un nom | 1.0.4 (macOS) | oui si le modèle rend une adresse : le nôtre rend attr "name", forme confirmée sous Windows dans #26071 | 4 | 2 | 3 | modèle GetAllInterfaces … attr "name" | tests/test_portable_interface_reseau.py | #10521 (lue), #3675 (titre seulement) |
| 3 | raw_exec ne trouve pas l'exécutable sous Windows | PATH de l'agent (SYSTEM) différent de celui de l'utilisateur ; Nomad n'interpole pas ${env["PATH"]} dans env | toutes | oui : worker Prefect et TruffleHog lancés par raw_exec | 4 | 4 | 3 | PATH écrit en entier dans le job (PR 196) | tests/test_eau_fuites_sans_machine.py | #11659 (agent neuf : cause = binaire absent sur le client), essai local 1.10.5 pour ${env["PATH"]} |
| 4 | kill_signal pas respecté sous Windows | arrêt forcé de la tâche | ouverte | oui : arrêt du worker Prefect au drain (batterie) sans fin propre | 3 | 4 | 4 | contournement du mainteneur (tgross) : kill_signal = "SIGINT" sur la tâche windows du job prefect-worker, posé le 19/12 (reprise) | tests/test_prefect_reprises.py | #13430 (lu par un agent neuf) |
| 5 | Allocation raw_exec Windows bloquée à l'arrêt : « Error sending ctrl-break event: No process is on the other end of the pipe », processus jamais tué (« Resources may have been leaked ») | Shutdown de l'exécuteur rend la main quand ctrl-break échoue, sans le kill forcé après le délai | 2.1.1 (notre version), Windows Server 2025 ; ouverte, sans réponse ni correctif | oui : chaque nouvelle version du job prefect-worker ou pause sur batterie arrête l'allocation du portable ; signe : deux workers au nom du portable dans « Où le travail a vraiment tourné » (eau.txt) | 3 | 2 | 3 | aucun correctif officiel ; alerte PortableDeuxWorkersPrefect (19/12) : plus d'un processus prefect.exe sur le portable pendant 3 min (windows_exporter, collecteur process) | outils/tests_prometheus/workers_prefect.yml | #28775 (lue le 18/12 19:12) |
| 6 | Échecs intermittents de l'exécuteur quand les journaux de tâche sont actifs (raw_exec, Windows) | ouverte | ouverte | oui : journaux de tâche actifs par défaut | 3 | 3 | 4 | aucun encore | à écrire | #26824 (titre seulement) |
| 7 | raw_exec Windows : « logmon: Unrecognized remote plugin message » | ouverte | ouverte | oui (raw_exec Windows) | 3 | 2 | 4 | aucun encore | à écrire | #11939 (titre seulement) |
| 8 | L'agent ne redémarre pas sous Windows : « funlock error: The segment is already unlocked » | ouverte | ouverte | oui : la tâche planifiée relance l'agent (secteur, démarrage) | 4 | 2 | 4 | aucun encore : la lecture du portable dans etat/nomad_lecture.txt le montrerait | à écrire | #10086 (titre seulement) |
| 9 | Fuite de poignées de processus puis plantage de l'agent | ouverte | ouverte | oui (agent Windows longue durée) | 4 | 2 | 4 | aucun encore | à écrire | #10332 (titre seulement) |
| 10 | Tâches non démarrées, « Reattachment process not found » (nœud unique) | ouverte | ouverte | peut-être : redémarrage de l'agent avec des allocations raw_exec | 3 | 2 | 4 | aucun encore | à écrire | #16922 (titre seulement) |
| 11 | MemoryReservation non pris en charge sous Windows | ouverte | ouverte | à vérifier : le job prefect-worker réserve 300 Mo sur le groupe windows | 2 | 3 | 3 | aucun encore | à écrire | #28803 (titre seulement) |
| 12 | drain_on_shutdown ne retient pas l'arrêt | fermée | versions avant le correctif | oui : drain_on_shutdown posé sur le portable et les clients Linux | 3 | 2 | 4 | vérifier la version du correctif dans les notes de version | à écrire | #23937 (titre seulement) |
| 13 | Échec de mise à niveau : « network interface fingerprinting failed » (client Linux) | /sbin/ip absent sur le client Linux | 1.7.x Linux ; le rapporteur dit que le client Windows démarre normalement | non pour le portable (Windows) ; à vérifier pour la tour et le VPS (ip présent sur Ubuntu) | 3 | 1 | 3 | aucun : iproute2 est installé sur Ubuntu | à écrire | #20068 (relu par un agent neuf le 18/12) |
| 14 | win_unzip « creates » ne remplace jamais nomad.exe quand la version monte | notre rôle : l'archive n'est décompressée que si nomad.exe est absent | notre rôle | oui : une montée de version Renovate ne changerait pas le binaire du portable | 4 | 4 | 3 | à corriger : décompresser quand la version de nomad.exe diffère | à écrire | revue d'un agent neuf 18/12 |
| 15 | Volumes hôtes dynamiques « unavailable » après le redémarrage d'un client, jobs non placés (« missing compatible host volumes ») | le client s'inscrit avant son premier battement ; seule l'inscription remet ses volumes « ready » | 1.11.3 et 2.1.1 (ouverte) | oui : volume backstage-postgres sur la tour (19/12) | 4 | 3 | 4 | aucun réglage ; si vu, redémarrer l'agent de la tour (nouvelle inscription) ; détail dans backstage.md ligne 10 | aucun | #28868 (lue, ouverte) |
| 16 | check_restart.grace ignoré par le provider de services nomad : la tâche est relancée pendant sa période de grâce | le provider nomad lance les sondes tout de suite | 2.1.1 (ouverte) | oui pour un service long à démarrer (Backstage) ; l'autoscaler (grâce 60 s, démarrage court) n'est pas concerné | 4 | 4 | 3 | pas de check_restart sur le job backstage | tests/test_backstage_nomad.py | #28832 (lue, ouverte) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 18/12 18:53 ET | agent du portable en code 1, absent de Nomad | ligne 1 | PR 202, tests/test_portable_interface_reseau.py |
| 18/12 18:11 ET | passage de la tour figé sur la lecture du portable (Mitogen + Windows) | Mitogen ne gère pas Windows ; aucune tâche n'avait de délai | PR 200 et 201 (stratégie normale, task_timeout 1200) |
