# Pannes connues — Amazon Associates (#349)

Base d'erreurs connues lue avant l'installation/la réparation ([R-15]). Module : `nomad/jobs/amazon-associates.nomad.hcl`
(+ `slo/amazon-associates.yaml`, fiche `docs/SLO_MODULES.json` 349). Lues avant la mise en service.

| # | panne | cause | parade | source |
|---|-------|-------|--------|--------|
| A1 | `login jwt-nomad sans client_token (role amazon-associates applique ?)` | le rôle `amazon-associates` n'existe pas encore sur le vault vivant (le bloc `initialize` ne rejoue qu'au bootstrap d'un stockage vide) | appliquer la policy + le rôle une fois : `nomad/brouillons/openbao-administration-amazon-associates.nomad.hcl` (docs/AMAZON_ASSOCIATES.md, étape 1) | patron coffre-web / depot-cles |
| A2 | `tracking_id absent` / HTTP 404 à la lecture du secret | Ocyan n'a pas encore déposé `tracking_id` dans `secret/data/fournisseurs/amazon-associates` | déposer via `coffre_assistant.sh` ou coffre-web (docs/AMAZON_ASSOCIATES.md, étape 2) ; jamais par le chat | registre #349 « seule étape d'Ocyan : se connecter une fois » |
| A3 | `tracking_id mal forme` | valeur sans le suffixe de marché `-NN` (ex. `-20`) | corriger au coffre (un identifiant Amazon finit par `-NN`) | forme des tags Amazon Associates |
| A4 | lien refusé : `domaine … raccourcisseur refuse` | cible `amzn.to` / `a.co` / `bit.ly`… | ne jamais mettre de raccourcisseur devant un lien d'affiliation : Amazon ne paie pas après une redirection | registre #349 |
| A5 | conteneur tué SIGTERM 143 | `cpu_hard_limit=true` étrangle une app qui tourne en continu | ici le job est un script court (pas de `cpu_hard_limit`) ; ne pas l'ajouter | MEMORY cpu_hard_limit, #337 |
| A6 | OpenBao injoignable depuis le conteneur | pont Docker ne joint pas 100.64.0.2 | `network_mode = "host"` + adresse via `nomadService "openbao"` (jamais en dur) | docs/erreurs_connues/nomad.md R4 |
| A7 | preuve illisible / fausse descente ~1 h après l'ajout à `verite_slo` | nouvelle sonde Gatus `slo-amazon-associates` rouge tant qu'aucune donnée n'a coulé | transitoire attendu ; monte seul dès le 1er canari vert (fenêtre > cadence) | MEMORY #30, canari-preuve-illisible |
| A8 | (extension gated) Playwright bloqué / captcha à la connexion Associates Central | IP de datacenter, 2FA, ou session expirée | extension non bâtie ici : connexion une fois d'Ocyan + IP stable (VPS), à prouver par un 2e objectif Sloth | docs/AMAZON_ASSOCIATES.md |
