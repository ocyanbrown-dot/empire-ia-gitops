# Intégration : Conftest refuse une adresse publique dans la config (Issue #37, point d)

ci/maillage_adresses.py liste chaque adresse IPv4 écrite dans site.yml, group_vars, host_vars, inventory, nomad et roles ;
policy/maillage/ip_publique.rego refuse toute adresse hors maillage (100.64/10), privée, locale, sauf 1.1.1.1 (canari
Internet de verite). Un échantillon fautif (203.0.113.10) doit être refusé à chaque CI.

Le lien API de la release github-mcp-server (403 de lychee sans jeton) est vérifié sur la page publique de la release (outils/liens_roles.py).
