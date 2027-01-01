# Actions correctives et préventives (CAPA), règle [R-20]

Ocyan 18/12 22:24Z : « s'il y a une correction, là, faut pas que ça soit à chaque fois du cas par cas. » Chaque erreur
a sa ligne : ce qui est arrivé, la classe d'erreur (ce qui permettrait la même erreur ailleurs), et la garde qui bloque
toute la classe. La garde est l'identifiant d'un test de ci/regles/regles.py (la CI refuse un identifiant qui n'existe
pas). Une erreur sans garde de classe n'est pas corrigée.

[#54] Champ « sonde » optionnel : une ligne peut relier la dérive opérationnelle d'une sonde Gatus à sa classe corrigée
en portant le marqueur `sonde:<nom>` dans sa case Erreur ou Classe (plusieurs possibles, noms `[A-Za-z0-9_-]`). Le job
capa-couverture (module 54) lit ces marqueurs — des LIGNES DE TABLEAU seulement, jamais cette prose — et compte une
sonde rouge depuis plus de 24 h comme COUVERTE dès qu'une ligne la nomme, NON COUVERTE sinon (backlog visible
`empire_capa_non_couvertes`). Le marqueur reste DRY (un seul registre) et ne touche pas la garde de classe : chaque ligne
garde ses 5 cases et sa garde existante. Aucune ligne n'est ajoutée ici pour forcer le vert (la charte l'interdit).

| Date | Erreur | Classe | Garde de classe | PR |
|------|--------|--------|-----------------|----|
| 2026-12-18 | PR 190 : le rôle nomad soumettait aussi les jobs déjà soumis par le play « Jobs Nomad », et le job lisait une meta pas encore posée | code écrit sans lire ce qui fait déjà la même chose, et testé seulement par un test du même auteur, jamais joué pour de vrai | workers_prefect_nomad | #191 |
| 2026-12-18 | même erreur : Molecule ne joue que 17 rôles sur 44 (pas nomad), sa barrière a été sautée sur la PR 190 | rôle jamais essayé pour de vrai par Molecule | molecule_couverture | #193 |
| 2026-12-19 | PR 247 : prometheus.yml validé par promtool check config avant que regles/niveaux.yml soit posé dans la même boucle ; passage de la tour en code 2 à 04:59Z, niveaux jamais chargés | configuration validée par l'outil officiel qui lit un fichier posé plus tard dans la même boucle | fichiers_avant_validation | #255 |
| 2026-12-19 | PR 278 : le rôle falco masquait falcosidekick.service, qu'il pose lui-même dans /etc/systemd/system ; systemd refuse (« File ... already exists »), le passage root du VPS échoue à 07:44Z et le play s'arrête avant node_exporter | masquer une unité que le même rôle pose dans /etc/systemd/system | masque_unite_posee | #239 |
| 2026-12-19 | PR 488 : l'archive du build officiel de bpftune, extraite à la racine du VPS, pose /etc/init.d/bpftune (script OpenRC) ; systemctl enable passe par update-rc.d, qui le refuse ; passage root du VPS en échec à 08:07Z | archive extraite à la racine qui pose un script d'init d'un autre système de démarrage | archive_racine_sans_initd | #239 |
| 2026-12-19 | Budget d'erreur « nan % » pour alertmanager, langfuse, prefect et prefect-worker-tour : une fenêtre de 5 min sans événement divise 0 par 0, et la moyenne de Sloth sur 30 j garde ce NaN | total d'événements compté par increase() ou rate() sans « > 0 » | sli_sans_trafic | #238 |
| 2026-12-19 | 28 envois d'Alertmanager refusés par ntfy, code 40041 : un groupe de ModuleDescend dépasse 4096 octets une fois le modèle appliqué | récepteur ntfy sans borne sur le nombre d'alertes par message | ntfy_message_borne | #238 |
| 2026-12-19 | Netdata en job Nomad sur le VPS depuis 14:28Z (allocation 8b3606c1), mais cAdvisor mesure encore netdata.service à 0,023 cœur de 15:10Z à 15:40Z : le rôle n'attend le conteneur que 2 min puis relance l'unité, et le passage root ne rejoue un rôle inchangé que toutes les 6 h | bascule d'une unité vers un job Nomad décidée sur une attente plus courte que le premier démarrage du conteneur | bascule_attente | #239 |
| 2026-12-19 | portable_linux : « essai à blanc pas propre », rien appliqué chaque minute depuis 17:57Z ; le seul rôle root changé (docker_data_root) vise la tour, l'essai partiel ne jouait aucune tâche pour l'hôte et n'écrivait aucun bilan | passage partiel qui juge l'essai sur une ligne de bilan absente quand aucun rôle changé ne vise l'hôte | essai_hote_non_vise | #239 |
| 2026-12-19 | passage de la tour en code 2 à 13:59 ET : « nomad job plan » refuse canari-nomad.nomad.hcl, « log storage (100 MB) must be less than requested disk capacity (10 MB) » | job Nomad dont l'ephemeral_disk est plus petit que les journaux gardés par défaut (10 x 10 Mo par tâche) | nomad_journaux_disque | #598 |
| 2026-12-19 | portable1 neuf, play alimentation_portable à 21:30Z : « Destination directory /etc/systemd/logind.conf.d does not exist » ; même classe le même jour pour caddy.service.d et nomad.service.d, corrigés avant d'échouer | fichier posé par copy ou template dans un dossier de compléments de /etc/systemd que ni systemd ni le paquet ne créent | dossier_systemd_cree | #610 |
| 2026-12-19 | poussée maillage --limit empire-ia-portable2 à 22:52Z : « File not found headscale_preauth.key », la clé existait sur le VPS | ansible_host (192.168.0.98) passé en variable de ligne de commande donné dans la commande : une variable de la ligne de commande s'impose à tous les hôtes, y compris au VPS de la tâche déléguée (slurp delegate_to: vps), qui a lu sur portable2 | connexion_jamais_en_extra_vars | #610 |
