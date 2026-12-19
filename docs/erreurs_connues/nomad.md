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
    texte complet lu pour #26071 et #10521. Les lignes « titre seulement » sont à confirmer par la lecture de l'issue.
  - notes de version : pas encore lues de 2.1.1 à la dernière (à faire avant la prochaine montée de version)
  - doc : client.network_interface (go-sockaddr), bind_addr

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Agent client Windows sort en code 1 : « fingerprinting failed: … No default interface found with matching IP » | sans network_interface, l'empreinte réseau cherche l'interface de la route par défaut ; l'adresse liée (maillage) n'y est pas | toutes, Windows (reproduit en 1.10.1) | oui : vécu le 18/12 18:53 sur le portable | 5 | 5 | 2 | client.network_interface en go-sockaddr sur 100.64.0.0/10 (PR 202) | tests/test_portable_interface_reseau.py | #5298, #26071 (lue) |
| 2 | network_interface en go-sockaddr refusé (« route ip+net: no such network interface ») | modèle qui rend une adresse au lieu d'un nom | 1.0.4 (macOS) | oui si le modèle rend une adresse : le nôtre rend attr "name", forme confirmée sous Windows dans #26071 | 4 | 2 | 3 | modèle GetAllInterfaces … attr "name" | tests/test_portable_interface_reseau.py | #10521 (lue), #3675 (titre seulement) |
| 3 | raw_exec ne trouve pas l'exécutable sous Windows | PATH de l'agent (SYSTEM) différent de celui de l'utilisateur ; Nomad n'interpole pas ${env["PATH"]} dans env | toutes | oui : worker Prefect et TruffleHog lancés par raw_exec | 4 | 4 | 3 | PATH écrit en entier dans le job (PR 196) | tests/test_eau_fuites_sans_machine.py | #11659 (titre seulement), essai local 1.10.5 |
| 4 | kill_signal pas respecté sous Windows | arrêt forcé de la tâche | ouverte | oui : arrêt du worker Prefect au drain (batterie) sans fin propre | 3 | 4 | 4 | aucun encore : reprise par Prefect (retries, cache) à vérifier | à écrire | #13430 (titre seulement) |
| 5 | Fuite de ressources avec raw_exec sous Windows | ouverte | ouverte | oui : worker Prefect en raw_exec sur le portable | 3 | 3 | 4 | aucun encore : relevé des poignées à ajouter à eau.txt | à écrire | #28775 (titre seulement) |
| 6 | Échecs intermittents de l'exécuteur quand les journaux de tâche sont actifs (raw_exec, Windows) | ouverte | ouverte | oui : journaux de tâche actifs par défaut | 3 | 3 | 4 | aucun encore | à écrire | #26824 (titre seulement) |
| 7 | raw_exec Windows : « logmon: Unrecognized remote plugin message » | ouverte | ouverte | oui (raw_exec Windows) | 3 | 2 | 4 | aucun encore | à écrire | #11939 (titre seulement) |
| 8 | L'agent ne redémarre pas sous Windows : « funlock error: The segment is already unlocked » | ouverte | ouverte | oui : la tâche planifiée relance l'agent (secteur, démarrage) | 4 | 2 | 4 | aucun encore : la lecture du portable dans etat/nomad_lecture.txt le montrerait | à écrire | #10086 (titre seulement) |
| 9 | Fuite de poignées de processus puis plantage de l'agent | ouverte | ouverte | oui (agent Windows longue durée) | 4 | 2 | 4 | aucun encore | à écrire | #10332 (titre seulement) |
| 10 | Tâches non démarrées, « Reattachment process not found » (nœud unique) | ouverte | ouverte | peut-être : redémarrage de l'agent avec des allocations raw_exec | 3 | 2 | 4 | aucun encore | à écrire | #16922 (titre seulement) |
| 11 | MemoryReservation non pris en charge sous Windows | ouverte | ouverte | à vérifier : le job prefect-worker réserve 300 Mo sur le groupe windows | 2 | 3 | 3 | aucun encore | à écrire | #28803 (titre seulement) |
| 12 | drain_on_shutdown ne retient pas l'arrêt | fermée | versions avant le correctif | oui : drain_on_shutdown posé sur le portable et les clients Linux | 3 | 2 | 4 | vérifier la version du correctif dans les notes de version | à écrire | #23937 (titre seulement) |
| 13 | Échec de mise à niveau : « network interface fingerprinting failed » (client) | fermée | à lire | oui à la prochaine montée de version (Renovate) | 4 | 2 | 3 | network_interface posé aussi côté Linux si la lecture le confirme | à écrire | #20068 (titre seulement) |
| 14 | win_unzip « creates » ne remplace jamais nomad.exe quand la version monte | notre rôle : l'archive n'est décompressée que si nomad.exe est absent | notre rôle | oui : une montée de version Renovate ne changerait pas le binaire du portable | 4 | 4 | 3 | à corriger : décompresser quand la version de nomad.exe diffère | à écrire | revue d'un agent neuf 18/12 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 18/12 18:53 ET | agent du portable en code 1, absent de Nomad | ligne 1 | PR 202, tests/test_portable_interface_reseau.py |
| 18/12 18:11 ET | passage de la tour figé sur la lecture du portable (Mitogen + Windows) | Mitogen ne gère pas Windows ; aucune tâche n'avait de délai | PR 200 et 201 (stratégie normale, task_timeout 1200) |
