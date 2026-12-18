# RAPPELS d'Ocyan (ce qu'il a dit de « se rappeler »)

[R-00] Ocyan 17/12 15:41 UTC : « quand je dis rappelle toi en note sur le surtout dans hermes directement. pcq ici ta mémoire
se compresse. quand on le note ça ça se compresse pas ».

[R-00] Règle : chaque « rappelle-toi » d'Ocyan s'ajoute ici, par commit, avec la date et ses mots. Ce fichier est chargé dans
SOUL.md de Hermes à chaque passage d'ansible-pull, juste après le focus (docs/FOCUS.md). La sonde Gatus charte-chargee
n'est verte que si SOUL.md contient la dernière version de ce fichier. Un rappel se retire seulement quand Ocyan le dit
ou quand il est fait (la ligne dit alors « fait le JJ/MM » et la preuve).

1. [R-01] **17/12, pièces maison retirées.** Ses mots : « il faudra éventuellement regarder chaque module homemade qui a été
   supprimé pour voir si un module l'a bel et bien remplacé ou non. rappelle toi en. » Suivi automatique à chaque
   passage : etat/pieces_maison_suivi.md (verdict REMPLACÉE seulement si le remplaçant est EN SERVICE selon la charte,
   sinon RÉPOND ou TROU). Chaque TROU devient un lot (docs/FOCUS.md, point 5).
2. [R-02] **16/12, les portables de son père.** Ses mots : « mon père au moins 5 ordinateurs portable qui ne servent pas…
   mettre ubuntu sur chacun et les faire rentrer dans le système… rappelle toi en » et « tu me diras quand il faudra le
   faire ». À dire à Ocyan quand l'eau tient sur le VPS, la tour et le portable (etat/eau.txt) : chaque portable entre
   alors dans le pool Prefect et le maillage Headscale. Étape d'Ocyan : installer Ubuntu sur chacun.
3. [R-03] **17/12, Eversell.** Ses mots : « idéalement il va falloir REA eversell. on peux très bien le faire nous même et
   arrêter de payer se service. rappelle toi en » et « se n'est pas une priorité pour l'instant ». Eversell fonctionne
   (vérifié par Ocyan le 17/12 11:09) et reste le seul répondeur DM jusque-là. À reprendre quand Ocyan le dira.
4. [R-04] **17/12 18:53 UTC, lancement de sessions par Hermes en pause.** Ses mots, en réponse à la proposition de ne mettre en
   pause que ce lancement : « oui il fait chier ce qu'on essaye de faire. comment le faire arrêter? ». Hermes ne lance
   plus aucune nouvelle session (ouvriers du kanban, qui partaient en claude --cloud) jusqu'à : tous les modules EN
   SERVICE (etat/vrai_compte.txt). Réglage : `kanban.max_spawn: 0` dans roles/hermes_config/defaults/main.yml (pause
   officielle du répartiteur kanban, relue à chaque passage). Le reste de Hermes tourne : passerelle, voie Claude/GLM,
   cron, règles chargées. Pendant la pause, Hermes ne lance pas non plus `claude --cloud` lui-même : il écrit la carte
   et la laisse au todo. 2e réglage, pour les tâches cron qui lançaient elles-mêmes (heartbeat-ame, approfondissement) :
   `approvals.deny` bloque `*claude*--cloud*` et `*claude-tache*lancer*`, avant tout mode d'approbation. Relance :
   remplacer `max_spawn: 0` par `max_spawn: 1` et la liste `deny` par `deny: []`, par commit, et marquer ce rappel
   « fait le JJ/MM ». Essai CI : ci/verifs.sh refuse un commit qui relance sans retirer ce rappel.
5. [R-05] **18/12, le VPS bridé par Hostinger.** Le VPS srv1928513 est bridé par Hostinger quand ses crédits CPU sont
   vides : plafond d'environ 30 % de ses 2 cœurs, vol de CPU (steal) mesuré à 69 % le 18/12 de 01:00 à 01:30 ET
   (etat/eau_cause_vps.txt). Les crédits ne remontent que si la demande baisse. Ocyan le sait déjà (18/12 06:35Z « On le
   sait déja ») : ne jamais le lui présenter comme une nouvelle. Remède : sortir la charge du VPS (la tour contrôleur
   d'Ansible, host_vars/tour.yml, puis l'eau).
6. [R-06] **18/12, plus jamais de relecture de tous les modules.** Ocyan 18/12 07:53Z : « Plus de relecture de tous les
   modules. C'est terminé ». Aucun passage ne rejoue tous les rôles : ni passage complet, ni premier passage complet de
   la tour, ni contrôle de dérive nocturne. Chaque commit joue seulement les rôles que ses chemins touchent
   (roles_a_jouer.py), à partir du commit de référence gitops_reference_depart (group_vars/all.yml) quand aucun
   passage n'est encore noté. Un en-tête de site.yml touché ne rejoue rien. ci/verifs.sh (jamais_tout) refuse toute
   unité qui lance site.yml sans -e gitops_passage=rapide ni --tags.
