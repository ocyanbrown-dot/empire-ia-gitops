## Portable hybride : Ubuntu dans WSL2 posé par Ansible (issue #237)

FOCUS point 3 (l'eau). Ocyan 19/12 03:46Z, « JE DIS OUI! » à WSL2 sur son portable. Le rôle portable_windows installe
Ubuntu-24.04 dans WSL2 (wsl.exe de Program Files, sans lancement), le configure au premier démarrage par cloud-init
(utilisateur, systemd), pose .wslconfig (réseau miroir, 7 fils et 20 Go, jamais éteint à l'inactivité) et le démarre
par une tâche planifiée de l'utilisateur. Pannes connues lues avant : docs/erreurs_connues/wsl.md. État relevé dans
etat/portable_wsl_etat.txt. Prochaine PR : client Nomad Linux et node_exporter dans Ubuntu.
