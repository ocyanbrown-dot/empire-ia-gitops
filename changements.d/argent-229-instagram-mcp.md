## FOCUS point 3 — route naturelle : le serveur MCP Instagram (#229) lit ses clés d'OpenBao par son identité de charge

Refs #463 (issue « Module 229 : MCP Instagram (compte pro) » ; registre ligne 229). Premier CONSOMMATEUR ARGENT, et
patron des 5 autres (Postiz, Shopify, DSers, Instaloader, Amazon).

Ce que ça bâtit :
- `roles/verite/files/instagram_mcp_serveur.py` — serveur MCP (cœur argent) : publication image / reel / carrousel,
  lecture des statistiques, réponse aux commentaires, par l'API officielle Meta Graph, pour les 3 personas. Wrapper
  MINCE et auditable (aucun serveur MCP Instagram/Meta officiel n'existe ; les serveurs communautaires lus —
  joinhackyard/instagram-account-mcp ★2 dépend d'un tunnel Cloudflare, mikusnuz/meta-mcp ★39 sans file de publication —
  sont trop jeunes pour tenir des jetons « argent ») + enveloppe par le SDK MCP OFFICIEL (`mcp`, import paresseux) :
  aucun code tiers ne tient les jetons ([D-02] « l'officiel, sinon fastmcp »).
- `roles/verite/files/instagram_mcp.Dockerfile` + `instagram_mcp.requirements.txt` — image maison (non-root, SDK officiel).
- `nomad/jobs/instagram-mcp.nomad.hcl` — service, clés LUES au runtime d'OpenBao par l'OpenBao Agent (identité de charge,
  rôle `instagram-mcp`, politique `passerelle` = lecture `secret/data/fournisseurs/*`) rendues dans un fichier de l'alloc
  que le serveur lit (IG_ENV_FILE) ; port dynamique, `nomadService` à `${meta.maillage_ip}` (any-to-any, zéro IP en dur).
- `nomad/jobs/instagram-mcp-image.nomad.hcl` — build de l'image depuis la variable Nomad (source DRY du dépôt), smoke
  test `--selftest` après le push.
- `nomad/jobs/openbao.nomad.hcl` — rôle `instagram-mcp` ajouté au bloc initialize (calqué sur `coffre-web`).
- `tests/test_instagram_mcp.py` — preuve de câblage HORS LIGNE (requêtes Graph, portes sans-jeton, SLI cadencé), rouge→vert.
- `taches/instagram_mcp_image.yml` + play « Jobs Nomad ».

Prouvé maintenant (sans clés) : le CÂBLAGE — la logique argent (bâtir la bonne requête Graph, ne publier que pour un
persona dont la clé est déposée, ne jamais fuiter le jeton, compter les publications du jour) passe aux tests hors ligne,
et le serveur démarre + enregistre ses outils au smoke `--selftest` de l'image. ZÉRO secret dans le code, la sortie ou
les journaux : le jeton voyage en en-tête Authorization, les clés ne viennent que d'OpenBao.

En attente d'Ocyan (le tap) : le métier — un Reel qui part sur le compte et produit de l'engagement — n'est prouvable
qu'avec de vraies clés Meta (dépôt `secret/data/fournisseurs/instagram-meta/*`, docs/COFFRE_META_OAUTH.md). Le job reste
DORMANT (`count = 0`) ; la fiche #229 garde `preuve.travail = a_poser` (plafond honnête 4.x tant que la fonction métier
est illisible). Mise EN SERVICE = appliquer le rôle `instagram-mcp` une fois (job openbao-administration, panne connue 13
d'openbao.md) + déposer les clés + `count = 1`. Les sondes de la fiche (`publication-recente`, `plancher-reels-jour`) et
leur producteur seront câblés à la tranche 2, quand une vraie publication pourra les faire passer au vert.
