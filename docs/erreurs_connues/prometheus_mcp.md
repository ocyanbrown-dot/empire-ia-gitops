# Erreurs connues : serveur MCP du projet Prometheus (prometheus/prometheus-mcp, ancien tjhop/prometheus-mcp-server)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher.

- Version figée : v0.18.0 (25/04/2026), image ghcr.io/tjhop/prometheus-mcp-server:0.18.0 figée par empreinte dans
  nomad/jobs/prometheus-mcp.nomad.hcl ; seule version stable à ce jour (v0.19.0-rc.0 du 01/11/2026 sous le nouveau nom).
- Lu le : 19/12 11:40 ET, par : session fait maison (Claude)
- Sources lues :
  - issues : gh api search/issues « repo:prometheus/prometheus-mcp is:issue » (18 issues, titres lus) ;
    l'ancien dépôt tjhop/prometheus-mcp-server redirige vers le nouveau (recherche refusée, même dépôt)
  - code et historique : clone du dépôt, tag v0.18.0 (cmd/prometheus-mcp-server/main.go, pkg/mcp/server.go,
    pkg/mcp/registration.go, pkg/mcp/docs_updater.go) ; 217 commits de v0.18.0 à main (17/12/2026), correctifs
    fix(mcp) lus un par un
  - notes et doc : README de v0.18.0 et de main (drapeaux, transports, mesures, outils)
  - failles connues : Trivy (job Nomad trivy, scan quotidien des images de la tour)

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Un appel de modèle arrête Prometheus | l'outil quit appelle l'API de gestion ; Prometheus a --web.enable-lifecycle | toutes | oui : quit est dans « all » (défaut) | 5 | 2 | 4 | liste d'outils écrite sans quit (--mcp.tools) | tests/test_prometheus_mcp.py::test_outils_dangereux_eteints | README (tool list) |
| 2 | Données de Prometheus effacées par un appel de modèle | outils snapshot, delete_series, clean_tombstones (API d'administration) | toutes | non : --dangerous.enable-tsdb-admin-tools jamais posé, et l'API d'administration de Prometheus est fermée (Ocyan 18/12 18:13Z) | 5 | 1 | 3 | drapeau absent | tests/test_prometheus_mcp.py::test_outils_dangereux_eteints | README (TSDB Admin), #56 (titre) |
| 3 | /mcp/ (barre finale) rend la page d'accueil et non le serveur MCP | http.Handle("/mcp") n'attrape que le chemin exact ; « / » sert la page d'accueil | v0.18.0 | oui si l'adresse de Hermes portait une barre finale (celle de Graphiti en porte une) | 3 | 3 | 4 | url de Hermes sans barre finale | tests/test_prometheus_mcp.py::test_hermes_branche_sans_barre_finale | cmd/prometheus-mcp-server/main.go l. 284 et 406 |
| 4 | Sessions HTTP coupées après 10 min sans échange | --mcp.session-timeout 10m (v0.18.0, HTTP avec état) | v0.18.0 | oui : Hermes garde une session ouverte entre deux questions ; le client MCP de Hermes rouvre la session | 2 | 4 | 3 | aucun réglage : la reconnexion est celle du client (connect_timeout 30 s) | à écrire (lecture du journal de Hermes) | main.go l. 127 ; v0.19 passe à HTTP sans état |
| 5 | Une sonde Gatus ne peut pas appeler un outil | v0.18.0 garde une session (initialize puis appel) ; Gatus n'envoie qu'une requête | v0.18.0 | oui : le canari de la fiche 585 ne peut pas être une sonde Gatus à une requête | 3 | 5 | 2 | canari « à poser » dans la fiche ; trou écrit au plan, section 12 ; HTTP sans état arrive avec v0.19 | tests/test_prometheus_mcp.py::test_fiche_585 | pkg/mcp/server.go l. 171 ; README de main (« The HTTP transport is stateless ») |
| 6 | Appels annulés par le client comptés comme échecs | prom_mcp_tool_calls_failed_total compte l'annulation | v0.18.0 (corrigé après, c94943a) | oui : l'objectif de Sloth lit ce compteur | 2 | 2 | 4 | objectif 99 % (marge) ; monter à la version qui porte c94943a dès qu'elle est stable | à écrire | commit c94943a |
| 7 | Plantage des outils de gestion avec un RoundTripper vide | conteneur créé sans RoundTripper par défaut | v0.18.0 (corrigé après, fd64973, #213) | non : aucun --http.config ni jeton transmis, le client par défaut est utilisé | 3 | 1 | 4 | aucun --http.config | aucun | #213 (titre), commit fd64973 |
| 8 | Renovate ne voit pas les versions suivantes | l'image change de nom (ghcr.io/prometheus/prometheus-mcp depuis v0.19.0-rc.0, #186) | après v0.18.0 | oui : depName ghcr.io/tjhop/prometheus-mcp-server n'aura plus de nouvelle version | 2 | 5 | 2 | à la sortie de v0.19.0 stable, changer depName et image dans le job (Renovate ne le fait pas seul) | à écrire | #186 (titre), registre ghcr.io lu le 19/12 |
| 9 | Réponses énormes (list_rules, list_targets) qui remplissent le contexte du modèle | aucune troncature sur ces outils | ouverte (#118) | oui : nos règles de niveaux sont nombreuses | 2 | 3 | 3 | aucun : --prometheus.truncation-limit ne vise que query et series ; Hermes filtre par sa question | à écrire | #118 (titre) |
| 10 | Le serveur écoute sur toutes les interfaces | --web.listen-address « :8080 » par défaut | toutes | oui sans réglage (la tour a d'autres réseaux que le maillage) | 4 | 2 | 3 | --web.listen-address=100.64.0.2:8021 | tests/test_prometheus_mcp.py::test_job_nomad | README (drapeaux) |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
