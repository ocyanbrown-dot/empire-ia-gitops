# Carte des fonctionnalités : alertmanager-to-github

Règle [R-17] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. »

- Module : alertmanager-to-github, dépôt pfnet-research/alertmanager-to-github, ligne du registre 582
- Version figée : v0.3.2 (nomad/jobs/verite-issues.nomad.hcl, image ghcr.io figée par empreinte)
- Sources lues : README.md, Dockerfile, pkg/cli/cli.go, pkg/notifier/github.go, pkg/types/payload.go et les gabarits
  pkg/cli/templates de l'étiquette v0.3.2
- Lu le : 19/12/2026, par : session charte

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| ouverture d'issue | une issue par groupe d'alertes en feu | récepteur issues-github d'Alertmanager | ON | | suivi écrit à la main des modules à pousser |
| fermeture automatique | ferme l'issue quand l'alerte est résolue | --auto-close-resolved-issues (vrai par défaut) | ON | | |
| réouverture | rouvre l'issue si l'alerte revient | comportement par défaut | ON | | |
| fenêtre de réouverture | nouvelle issue au lieu de rouvrir après un délai | --reopen-window | OFF | une seule issue par module, toute l'histoire au même endroit (choix de la session charte) | |
| identifiant d'alerte | clé qui retrouve l'issue | --alert-id-template=module-<numéro> | ON | | |
| étiquettes par gabarit | étiquettes calculées depuis l'alerte | --labels (pousse-en-service, session:<session>) | ON | | |
| gabarits du titre et du corps | texte de l'issue | --title-template-file, --body-template-file | ON | | |
| dépôt par alerte | autre dépôt selon les étiquettes atg_owner et atg_repo | étiquettes d'alerte | SANS OBJET | un seul dépôt de coordination | |
| saut de fermeture | garde une issue ouverte | annotation atg_skip_auto_close | SANS OBJET | la règle 11 ferme toujours à EN SERVICE | |
| application GitHub | authentification par application au lieu d'un jeton | --github-app-id et suivants | SANS OBJET | jeton classique d'Ocyan déjà posé (coordination_github) | |
| GitHub Enterprise | autre serveur GitHub | --github-url | SANS OBJET | github.com | |
| mesures | appels à l'API de GitHub par statut, reste du quota | /metrics (job verite-issues de Prometheus) | ON | | |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| colonne Statut de docs/REGISTRE_MODULES.md comme liste des modules à pousser (issue #248) | une issue ouverte par module sous EN SERVICE | issues pousse-en-service ouvertes = modules sous EN SERVICE dans Prometheus |

## Ce que ce module ne fait pas

Il ne calcule aucun niveau (Prometheus le fait) et n'assigne aucune session : l'étiquette session: vient de la fiche.
