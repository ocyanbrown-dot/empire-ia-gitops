## 20/12 : EliteBook joint par la tour comme les autres, 5 serveurs Nomad (FOCUS point 3)

Ocyan 20/12 : « il doit être inclu comme les autres et il devrait avoir le même mot de passe que les autres ».
Fait à la main le 20/12 (raccourci du jour), ici pour que le dépôt dise la même chose que les machines.

- host_vars/portable_linux.yml : ansible_port 2222 (sshd d'Ubuntu WSL ; le 22 de 100.64.0.3 reste à Windows).
- roles/nomad/tasks/main.yml : become sur la tâche ufw (échouait sans -b).
- roles/nomad/templates/nomad.hcl.j2 : autopilot last_contact_threshold = 200 ms x raft_multiplier (réglé à 1s à la main sur le cluster).
