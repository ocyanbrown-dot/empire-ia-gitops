## 20/12 12:30 AM ET : session remote-control-nomad, trio de l'EliteBook et dossier de connexion du job claude-rc (FOCUS point 3)

Refs #656, registre 5. Ocyan 20/12 12:17 AM ET : « Envoie-lui » (trio complet de l'EliteBook, jeton à part).

- roles/nomad : client WSL2 (nomad_wsl), réserve disque calculée sur l'espace libre du vrai C: de Windows (df de /mnt/c) ;
  Nomad n'y alloue au plus que 85 % de ce libre, plus jamais le disque virtuel de WSL (1 031 027 Mio).
- nomad/jobs/claude-rc.nomad.hcl : CLAUDE_CONFIG_DIR=/home/godadmin/.claude-rc (tâches claude-rc, jeton, etat) ; jeton,
  .claude.json et sessions/ au job seul, le reste de ~/.claude lié. Cause : le 19/12 de 11:41 à 11:43 PM ET, un
  rafraîchissement partagé avec l'ancien hôte tmux a déconnecté le job.
