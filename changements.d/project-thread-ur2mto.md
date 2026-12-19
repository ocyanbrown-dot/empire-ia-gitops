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
