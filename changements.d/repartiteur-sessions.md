### Répartiteur Nomad des sessions, route dorée (module 589, issue #661)

FOCUS point 3 (l'eau : chaque machine porte la même part de sa capacité).

- Ocyan 20/12 1:20 AM ET : « que toutes les tâches soient gérer par [Nomad] … et que tous les appareils soient utilisée
  au même niveau » ; 1:54 AM ET (NFS sans le VPS) : « Ça marche alors j'accepte et je donne mon consentement ».
- Hook PreToolUse (updatedInput) posé par le rôle repartiteur : chaque commande Bash part en `nomad job dispatch`
  (job session-commande-<origine>), rien n'est refusé, sur place si Nomad ne répond pas.
- /home/godadmin de la tour en NFSv4 (v4 seulement, all_squash vers godadmin) vers portable1 à 3 et portable_linux,
  par le maillage Headscale seulement, jamais le VPS ; portable4 prévu dans l'inventaire, sauté tant qu'il n'a pas
  d'adresse. Dossier temporaire des sessions dans ~/.cache/claude-tmp (lien /tmp/claude-1000 posé par claude-rc).
- Capteur « processus hors Nomad », canari, objectif Sloth slo/repartiteur.yaml, sonde Gatus au corps
  repartiteur-route-doree.
- Pièces maison ajoutées à ci/regles/pieces_depot.txt ([F-05], choix écrit) : route_nomad.py (hook et lanceur : aucun
  module officiel ne confie les commandes de Claude Code à Nomad ; le hook PreToolUse est le point d'extension officiel,
  le lanceur n'appelle que l'API de dispatch), capteur_hors_nomad.py (aucun exportateur officiel ne compte les processus
  d'une session hors du cgroup de Nomad) et poser_hook.py (aucun module Ansible officiel ne fusionne un tableau JSON ;
  remplacé dès qu'une collection officielle le fera). Remplaçant visé : un exécuteur distant natif de Claude Code.
- 20/12 ~3 h ET (Ocyan 2:45 AM ET, « Oui ») : seul ~/travail est partagé (sessions, relais, dossier temporaire, clone
  GitOps et worktrees qui y sont créés ; liens aux anciens chemins, rien de supprimé), subtree_check ; ~/.ssh ne sort
  plus de la tour. Les commandes qui parlent au VPS (ssh vps, gh, git push/pull/fetch) et celles lancées hors de
  ~/travail restent sur la tour (job session-commande-<origine>-origine). ansible-lint de la PR remis au vert.
