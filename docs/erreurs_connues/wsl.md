# Erreurs connues : WSL2 et Ubuntu sur le portable (microsoft/WSL, Canonical Ubuntu on WSL)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15]. Module
posé par le rôle portable_windows (tasks/wsl.yml), issue #237 : un Ubuntu dans WSL2 devient le client Nomad Linux du
portable (Ocyan 19/12 03:46Z, « JE DIS OUI! »).

- Version figée : WSL 3.0.5.0 déjà installé sur le portable (etat/portable_wsl.txt, relevé du 18/12 05:19Z, noyau
  6.18.58.1-1) ; distro Ubuntu-24.04 (roles/portable_windows/defaults/main.yml), même Ubuntu que la tour et le VPS
- Lu le : 18/12 23:15 ET (19/12 04:15Z), par : session WSL2 (Claude)
- Sources lues :
  - issues microsoft/WSL : #9231 (session 0), #8835 (Planificateur de tâches), #13291 (services suspendus),
    discussion #8659 (vmIdleTimeout), #10632 et #10683 (réseau miroir), discussion #14261 (démarrage sans session)
  - issues et forums Nomad : discuss.hashicorp.com « Nomad, WSL and bridge networking » ; doc du pilote docker
  - doc : learn.microsoft.com/windows/wsl/wsl-config, /windows/wsl/networking, /windows/wsl/basic-commands ;
    tailscale.com/kb/1295/install-windows-wsl2 ; Canonical « Automatic setup of Ubuntu on WSL with cloud-init »
  - failles connues : pas encore passées par Trivy

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | wsl.exe répond « Access is denied » par SSH ou en tâche planifiée | le wsl.exe de System32 ne marche pas en session 0 ; celui de « C:\Program Files\WSL » oui depuis WSL 2.0.0 | 2.0.0 et après pour Program Files | oui : Ansible joint le portable par SSH | 5 | 3 | 2 | portable_wsl_exe = C:\Program Files\WSL\wsl.exe partout | tests/test_portable_wsl.py (test_wsl_exe_de_program_files_jamais_system32) | #9231 (lue) |
| 2 | Le distro s'arrête une quinzaine de secondes après la dernière commande, même avec systemd ; Nomad et node_exporter avec lui | instanceIdleTimeout (15 000 ms par défaut, section [general]) ; vmIdleTimeout ne garde que la VM | 2.5.7 et après (rapporté) ; réglage documenté dans wsl-config | oui : aucun terminal ouvert sur le portable | 5 | 5 | 3 | [wsl2] vmIdleTimeout=-1 et [general] instanceIdleTimeout=-1 dans .wslconfig | tests/test_portable_wsl.py (test_wslconfig_miroir_plafonds_et_jamais_eteint) | #13291, discussion #8659, doc wsl-config (lues) |
| 3 | WSL lancé par une tâche planifiée « que l'utilisateur soit connecté ou non » ne démarre pas (code 4294967295 ou 2147942401) | session 0, wsl.exe de System32, ou compte SYSTEM (« Running WSL as local system is not supported ») | 1.x à 2.1 rapportés ; mixte après | oui : le distro doit repartir après un redémarrage | 4 | 3 | 3 | tâche planifiée du compte d'Ocyan, jeton de session (ligne 13), wsl.exe de Program Files, déclencheurs ouverture de session + toutes les 5 min | tests/test_portable_wsl.py (test_distro_demarre_par_l_utilisateur_jamais_system) ; preuve : etat/portable_wsl_etat.txt (tache_planifiee, code 0) | #8835, #9231, discussion #14261 (lues) |
| 4 | Tailscale dans WSL2 ne marche pas si Tailscale tourne aussi sur Windows (paquets Tailscale dans Tailscale), MTU 1280 trop petit | double encapsulation | toutes | oui si on installait Tailscale dans Ubuntu | 4 | 2 | 2 | Tailscale sur Windows seulement ; réseau miroir : Ubuntu voit 100.64.0.3 de Windows | à écrire (aucun tailscaled dans le distro) | doc Tailscale kb/1295 (lue) |
| 5 | Réseau miroir : un port déjà pris par Windows ne peut pas être pris par Linux, et l'inverse | les deux côtés partagent les mêmes adresses | toutes en mode miroir | oui : l'agent Nomad Windows tient 4646 sur 100.64.0.3 tant que le client WSL2 n'est pas prouvé | 4 | 5 | 2 | client Nomad d'Ubuntu sur d'autres ports (http et plage dynamique) pendant la transition ; ignoredPorts si besoin | à écrire avec le client Nomad (PR suivante) | doc wsl-config (ignoredPorts) ; doc networking (lue) |
| 6 | Réseau miroir : aucune connexion entrante depuis le maillage vers Ubuntu (Prometheus ne lit pas node_exporter) | pare-feu Hyper-V actif par défaut (WSL 2.0.9+, Windows 11 22H2+) | toutes en mode miroir | oui : la tour doit lire node_exporter et Nomad dans Ubuntu | 4 | 5 | 2 | règles New-NetFirewallHyperVRule port par port (VMCreatorId {40E0AC32-46A5-438A-A0B2-2B479E8F2E90}), jamais « tout ouvert » | à écrire avec node_exporter (PR suivante) | doc networking (lue) |
| 7 | Réseau miroir : localhost et 127.0.0.1 refusés entre Windows et Linux | NetworkManager de systemd en conflit avec WSL ; corrigé chez certains par hostAddressLoopback | 2.0.x rapportés ; mixte après | faible : nos services passent par 100.64.0.3, pas par localhost | 2 | 2 | 4 | NetworkManager absent de l'image Ubuntu de WSL (à vérifier au relevé) | à écrire | #10632, #10683 (lues) |
| 8 | Empreinte « bridge » de Nomad désactivée dans WSL2 (« failed to detect bridge kernel module ») | le noyau WSL n'expose pas le module comme Nomad le cherche | rapporté sur noyau 5.15 ; à vérifier sur 6.18 | oui si un job demande le réseau bridge | 3 | 3 | 3 | aucun avant l'empreinte : la lire au premier démarrage de l'agent | à écrire avec le client Nomad | discuss.hashicorp.com « Nomad, WSL and bridge networking » (lu) |
| 9 | cloud-init ne s'applique pas : le fichier .user-data est lu au PREMIER démarrage seulement, et son nom doit être celui du distro | doc Canonical | Ubuntu 22.04 et après | oui | 3 | 3 | 2 | %USERPROFILE%\.cloud-init\Ubuntu-24.04.user-data écrit avant l'installation ; « cloud-init status --wait » attendu | tests/test_portable_wsl.py (test_ubuntu_installe_sans_lancement_puis_cloud_init) | doc Canonical cloud-init (lue) |
| 10 | Sortie de wsl.exe illisible (UTF-16), la liste des distros mal comparée | wsl.exe écrit en UTF-16 sauf WSL_UTF8=1 | toutes | oui : la tâche compare le nom du distro | 3 | 4 | 3 | WSL_UTF8=1 avant chaque lecture (déjà utilisé par le relevé du 18/12) | à écrire | relevé du 18/12 (etat/portable_wsl.txt) |
| 11 | .wslconfig changé sans effet | relu seulement au prochain démarrage de la VM (« wsl --shutdown ») | toutes | oui | 2 | 4 | 2 | wsl --shutdown quand le fichier change ; le travail Nomad du distro s'arrête et Nomad le replace | à écrire | doc wsl-config (lue) |
| 12 | Une installation figée (téléchargement, invite) bloque tout le passage de la tour, donc l'application de toutes les PR | session SSH sans Microsoft Store ; délai trop long (jusqu.à 4 essais de 30 min posés au départ) | toutes | oui : le passage de la tour est le seul chemin d'application | 4 | 3 | 3 | --web-download (téléchargement direct, sans le Store, doc basic-commands) ; 1 essai de plus au plus, 15 min chacun | tests/test_portable_wsl.py (test_installation_bornee_sans_store) | doc basic-commands (lue) ; passage de la tour sans fin lue de 04:31Z à 05:10Z le 19/12, cause non vérifiée |
| 13 | Tâche planifiée refusée : « password must be set when logon_type=s4u » | community.windows.win_scheduled_task exige un mot de passe pour S4U ; aucun mot de passe d'Ocyan n'est stocké | notre version de community.windows | oui : vécu au passage de la tour du 19/12 04:46Z | 3 | 5 | 2 | jeton de la session ouverte (interactive_token) : le distro part à l'ouverture de session, pas au démarrage sans session | tests/test_portable_wsl.py (test_distro_demarre_par_l_utilisateur_jamais_system) | passage de la tour du 19/12 04:46Z (etat/resume_gitops_tour.txt) |

Ce que node_exporter dans Ubuntu mesure : la VM de WSL2 (7 fils, 20 Go), pas Windows. La charge du portable entier se lit
dans windows_exporter (rôle portable_windows). Les deux mesures sont à garder distinctes dans Prometheus.

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 19/12 04:46Z | tâche EmpireIA-WSL refusée, passage de la tour en code 2 | win_scheduled_task exige un mot de passe pour S4U | ligne 13, tests/test_portable_wsl.py |
