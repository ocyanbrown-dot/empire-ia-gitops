## Portable hybride : Ubuntu dans WSL2 posé par Ansible (issue #237)

FOCUS point 3 (l'eau). Ocyan 19/12 03:46Z, « JE DIS OUI! » à WSL2 sur son portable. Le rôle portable_windows installe
Ubuntu-24.04 dans WSL2 (wsl.exe de Program Files, sans lancement), le configure au premier démarrage par cloud-init
(utilisateur, systemd), pose .wslconfig (réseau miroir, 7 fils et 20 Go, jamais éteint à l'inactivité) et le démarre
par une tâche planifiée de l'utilisateur. Pannes connues lues avant : docs/erreurs_connues/wsl.md. État relevé dans
etat/portable_wsl_etat.txt. Prochaine PR : client Nomad Linux et node_exporter dans Ubuntu.

## Portable hybride : Ubuntu de WSL2 client Nomad Linux, appliqué par lui-même (issue #237)

FOCUS point 3 (l'eau). Ubuntu dans WSL2 devient l'hôte portable_linux : client Nomad (ports 4656 et 33000-34999,
distincts de l'agent Windows), adresse du maillage retenue par son réseau (pas de tailscale0 dans WSL), passages root
appliqués par lui-même (gitops_racine, dépôt public en HTTPS), pare-feu Hyper-V ouvert au maillage port par port,
pause du client sur batterie lancée par l'utilisateur. Installation bornée (téléchargement direct, 15 min par essai).

## Portable hybride : tâches WSL2 au jeton de session, plus en S4U (issue #237)

FOCUS point 3 (l'eau). Le passage de la tour du 19/12 04:46Z a fini en code 2 : community.windows.win_scheduled_task
refuse S4U sans mot de passe, et aucun mot de passe d'Ocyan n'est stocké. Les trois tâches WSL2 du portable prennent
le jeton de la session ouverte ; Ubuntu démarre à l'ouverture de session (docs/erreurs_connues/wsl.md, ligne 13).

## Portable hybride : ports du pare-feu Hyper-V passés en paramètres à PowerShell (issue #237)

FOCUS point 3 (l'eau). Passage de la tour du 19/12 05:05Z en code 2 : la liste des ports collée en JSON dans le script
cassait l'analyse de PowerShell. Elle entre maintenant par « parameters » de win_powershell ; un test garde toute la
classe dans le rôle portable_windows (docs/erreurs_connues/wsl.md, ligne 14).

## Portable hybride : WSL2 joué juste après les réglages du portable (issue #237)

FOCUS point 3 (l'eau). Passage de la tour du 19/12 05:44:59Z : l'installation de Prefect par uv a échoué sur le
portable (dossier tenu, signalé sur #236) et les tâches WSL2, importées en dernier, n'ont pas été jouées. WSL2 ne dépend
ni de l'agent Nomad Windows ni de Prefect : il passe maintenant juste après les réglages.

## Portable hybride : règles Hyper-V déjà posées reconnues (issue #237)

FOCUS point 3 (l'eau). Relevé du 19/12 06:10Z : Windows rend l'adresse distante en masque, pas en /10 ;
comparée à « /10 », chaque règle était retirée puis reposée à chaque passage. Les deux écritures comptent maintenant.

## Portable hybride : première application des rôles root d'Ubuntu (issue #237)

FOCUS point 3 (l'eau). Relevé du 19/12 06:29Z : la minuterie gitops_racine d'Ubuntu tourne depuis 06:10Z mais nomad
n'est pas installé. Son passage commence par un essai à blanc, qui ne peut pas réussir sur un Ubuntu vierge ; la tour
et le VPS ont eu leur première application à la main. L'amorçage applique maintenant les rôles root une fois pour de
vrai, tant que nomad manque, et le relevé recopie historique.log (docs/erreurs_connues/wsl.md, ligne 15).

## Portable hybride : python3-debian posé avant la première application root d'Ubuntu (issue #237)

FOCUS point 3 (l'eau). Passage de la tour du 19/12 06:54Z : la première application root d'Ubuntu s'arrête au dépôt apt
de HashiCorp, « python3-debian is not installed » (ansible.builtin.deb822_repository). L'amorçage le pose avec git.

## Portable WSL2 : maillage_ip posé sur portable_linux, node-exporter peut s'y placer (issue #237)

FOCUS point 3 (l'eau). Relevé etat/portable_wsl_etat.txt du 19/12 07:59Z : portable_linux (Ubuntu de WSL2) est client
Nomad ready, sans allocation. Le job system node-exporter demande meta.maillage_ip ; la tâche des métadonnées dynamiques
du play « Jobs Nomad » sautait tout client sans prefect_file. Chaque clé est maintenant posée dès qu'elle est dans
host_vars : maillage_ip seul pour portable_linux, rien ne change pour tour, vps et portable. Test rouge puis vert :
tests/test_portable_wsl_meta.py.

## Portable WSL2 : portable_linux prend le plafond CPU du portable, 85 % (issue #237)

FOCUS point 3 (l'eau). portable_linux, absent de eau_plafonds_pct et de classe calcul, recevait le plafond le plus strict
(30 %), donc Nomad lui réservait 70 % de sa puissance. Nouvelle variable nomad_machine (défaut : le nom de l'hôte) : la
machine physique d'un client ; host_vars/portable_linux.yml la met à portable. Rien ne change pour les autres. Test
rouge puis vert : tests/test_portable_wsl_plafond.py.

## Portable WSL2 : deux pannes rencontrées ajoutées à la base d'erreurs connues (issue #237)

FOCUS point 3 (l'eau). docs/erreurs_connues/wsl.md : maillage_ip absent (PR 516) et plafond le plus strict (PR 517),
avec leur cause et leur test. Comportement inchangé.

## Portable WSL2 : disque d'Ubuntu borné à 20 Gio avant Docker (issue #237)

FOCUS point 3 (l'eau). Ocyan 19/12 16:01Z, oui à Docker Engine dans l'Ubuntu de WSL2 « en autant que docker ne prennent
pas toute la place de mon stockage de portable » (disque occupé à 87,2 %, Prometheus 16:02Z). Le rôle portable_windows
borne le disque d'Ubuntu à portable_wsl_disque_max_go (20 Gio) par la commande officielle wsl --manage --resize, jamais
le mode sparse (désactivé par Microsoft, microsoft/WSL#13075) ; le relevé dit la taille du disque, de ext4.vhdx, la
présence de Docker Desktop et l'état de Docker. Pannes 16 à 20 de docs/erreurs_connues/wsl.md lues avant Docker.
Test rouge puis vert : tests/test_portable_wsl_disque.py.

## Portable WSL2 : Docker Engine dans Ubuntu, disque borné d'abord (issue #237)

FOCUS point 3 (l'eau). Ocyan 19/12 16:01Z : « oh que oui. En autant que docker ne prennent pas toute la place de mon
stockage de portable ». Le rôle nomad pose Docker Engine (dépôt apt officiel de Docker) où host_vars dit nomad_docker
(portable_linux seulement), seulement quand le disque tient sous portable_wsl_disque_max_go, avec la rotation des
journaux et le ménage du cache de construction de Docker (daemon.json) ; les images inutilisées sont retirées par Nomad.
Sauté à l'essai à blanc tant que Docker manque (wsl.md ligne 21). Test rouge puis vert : tests/test_portable_wsl_docker.py.

## Portable WSL2 : pas de bride sur Docker, inventaire de la place du portable (issue #237)

FOCUS point 3 (l'eau). Ocyan 19/12 16:22Z : « non mais voir qu'est-ce qui prend bcq de place pour que docker le plus
confortable possible ». Le redimensionnement du disque d'Ubuntu à 20 Gio (PR 552) et la condition de taille avant Docker
(PR 556) sont retirés. Le rôle portable_windows écrit etat/portable_place.txt : place du disque C, dossiers de 0,5 Gio et
plus du plus gros au plus petit (robocopy /L, lecture seule), magasin de composants de Windows (DISM
/AnalyzeComponentStore). Rien n'est supprimé sans le oui d'Ocyan. Test rouge puis vert : tests/test_portable_wsl_disque.py.

## Portable WSL2 : disque d'Ubuntu rendu à la taille par défaut de WSL (issue #237)

FOCUS point 3 (l'eau). Le passage de 16:37Z a appliqué la PR 552 avant la PR 561 : le disque d'Ubuntu est passé de
1 To à 20 Gio (relevé etat/portable_wsl_etat.txt, 16:38Z, « L'opération a réussi »). Ocyan ne veut pas de bride (16:22Z) :
le rôle portable_windows le rend à 1 To par la même commande officielle, jamais plus petit. Test rouge puis vert :
tests/test_portable_wsl_disque.py (seul --resize permis : 1024GB, quand le disque est sous 900 Gio).
