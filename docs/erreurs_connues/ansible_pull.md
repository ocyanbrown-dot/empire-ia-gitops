# Erreurs connues : rôle ansible_pull (Mitogen, mitogen-hq/mitogen, dans le venv d'ansible-core du VPS)

Base d'erreurs connues, [R-15]. Écrite le 18/12 au soir (19/12 UTC, issue #21) quand gitops_mitogen_version a reçu sa
ligne « # renovate: ». Aucune version n'a changé dans cette PR (0.3.55, dernière sur PyPI, publiée le 17/11).

- Version figée : roles/ansible_pull/defaults/main.yml (gitops_mitogen_version)
- Lu le : 18/12 21:40 ET, par : session Renovate (Claude)
- Sources lues : PyPI (liste des versions de mitogen) ; commentaire du rôle (0.3.49 et plus : ansible-core 2.21). Titres
  seulement pour les issues : GitHub n'est pas joignable depuis la session qui a écrit ce fichier.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Une version de Mitogen ne connaît pas la version d'ansible-core | Mitogen suit chaque ansible-core par une liste de versions permises | toute montée de l'un sans l'autre | oui : ansible-core 2.21.7 figé | 4 | 3 | 2 | canari avant activation ; un passage qui sort autrement qu'en 0, 2 ou 75 coupe Mitogen (.coupe) | canari du rôle | notes de version de Mitogen (titres seulement) |
| 2 | VPS et tour sur deux versions de Mitogen | deux variables (gitops_mitogen_version, ansible_pull_tour_mitogen_version) | toute PR qui n'en monte qu'une | oui | 2 | 2 | 2 | les deux sont annotées pour Renovate (même depName, même PR groupée) | à écrire | notre installation |
| 3 | Rôle qui lit le fichier d'un autre rôle (plafonds de roles/eau/defaults/main.yml) pas rejoué quand ce fichier change | roles_a_jouer.py ne voyait que les fichiers du rôle lui-même | notre script (jusqu'au 19/12) | oui : rôles nomad et portable_windows | 3 | 4 | 4 | un rôle du play qui nomme le chemin entier du fichier changé est rejoué | essai du script (cas « fichier d'un autre rôle lu par ra ») et tests/test_nomad_plafonds.py::test_role_rejoue_quand_le_fichier_lu_change | notre installation |
| 4 | empire_unites_user.prom vide ou absent sur une machine | systemctl --user injoignable (pas de session utilisateur / lingering), ou fichier non touche par le role node_exporter sur cette machine | notre ajout (delais.py) | non bloquant : unites_user() degrade a vide sans lever, les delais GitOps continuent ; series absentes seulement | 1 | 3 | 2 | lecture injectable qui renvoie ([], {}) en cas d'echec ; fichier ajoute au touch utilisateur de node_exporter | tests/test_unites_user.py | notre installation (chantier visibilite-systemd) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 30/12 | Passages de 609 s (#923) et 611 s (#922) pour 5 min permises ; alertes GitopsCommitTropLent, GitopsHorsSynchro6min et SloBudgetAnsiblePullPassage | roles_a_jouer.py testait aussi le dossier parent d'un document : une fiche docs/erreurs_connues/ changée rejouait les 14 rôles qui citent ce dossier en commentaire, dont portable_windows (206 à 227 s) | docs/erreurs_connues/ ignoré, tests/test_fiche_erreurs_sans_rejeu.py (#876) |
| 30/12 | Passage de 650 s (#928, deux jobs Nomad et une note) pour 5 min permises ; alerte GitopsCommitTropLent | même défaut pour nomad/jobs/ : un job changé rejouait les rôles qui citent un autre job (verite, prefect_worker), et le dossier parent nomad/ attrapait l'adresse releases.hashicorp.com/nomad/{{ }} de portable_windows : #933, un seul job, rejouait 11 rôles | nomad/jobs/ : seulement le job nommé, le dossier entier ou un motif ; nomad/ seul ne compte plus, tests/test_job_nomad_sans_rejeu.py (#876) |
| 30/12 | 356 s de valide à appliqué pour #943 (un seul job Nomad) pour 5 min permises ; alertes GitopsCommitTropLent et SloBudgetAnsiblePullPassage | un commentaire, le motif d'un autre job (verite-*) et le chemin des variables Nomad (/v1/var/nomad/jobs/) comptaient comme une lecture du dossier : 5 rôles rejoués sans raison (verite, graphiti_tour, passage_litellm, gatus_preuves, ansible_pull) | lit_job compare le nom du job changé, hors commentaires, tests/test_job_nomad_sans_rejeu.py (#876) |
| 31/12 | Passage de la tour en code 2 à 09:15:42Z (#990), repris en code 0 à 09:30:27Z ; alerte GitopsPassageEnEchec en feu 70 min | « Serveur Nomad lu », une lecture de rapport, a dépassé ses 60 s (21 à 38 s d'habitude) ; indice concordant, pas prouvé : latence tour-VPS de 60 à 90 ms au lieu de 25 ms de 09:13:30Z à 09:15:00Z, et la lecture enchaîne des dizaines d'appels ; « timeout: » échoue sans passer par failed_when. L'alerte restait parce que delais.py n'écrivait le code qu'au premier passage d'un commit | ignore_errors sur les 5 lectures à délai du début du passage, reprise() dans delais.py, tests/test_lecture_du_passage_jamais_fatale.py |
