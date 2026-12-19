# Erreurs connues : headscale_serveur (juanfont/headscale, caddyserver/caddy) et Tailscale des portables Ubuntu

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] : le rôle
headscale_serveur (d'avant [R-15]) installe un nouveau module, Caddy, porte publique de Headscale (hs.n4yc0.digital,
oui d'Ocyan au 443 public le 19/12, forme « Caddy 8443 + DNAT » choisie par Ocyan le 19/12 ~21:00Z). Le même lot
inscrit les portables Ubuntu avec artis3n.tailscale (play « Tailscale sur les portables Ubuntu »). Plan :
docs/PLAN_MAILLAGE_PORTABLES.md.

- Version figée : Headscale 0.29.8 (roles/headscale_serveur/defaults/main.yml, headscale_version) ; Caddy 2.11.9
  (caddy_version, même fichier) ; artis3n.tailscale 1.2.1 (requirements.yml)
- Lu le : 19/12 16:00 ET, par : session Claude locale de la tour (maillage et portables)
- Sources lues :
  - issues : API GitHub (search/issues) sur juanfont/headscale (proxy, server_url, preauthkeys, 1.106),
    tailscale/tailscale (Ubuntu 26.04, MagicDNS, WSL), artis3n/ansible-collection-tailscale (toutes les ouvertes),
    caddyserver/caddy (« tls-alpn challenge port forward https_port » 12, « headscale reverse_proxy upgrade » 2,
    « default_bind address already in use » 11, « disable_http_challenge http_port » 1, « tls-alpn-01 NAT » 1)
  - doc : headscale.net/stable/ref/integration/reverse-proxy/ ; caddyserver.com/docs/caddyfile/options
    (http_port, https_port, default_bind, auto_https, servers protocols) ; README d'artis3n.tailscale
  - lu sur le VPS le 19/12 20:50Z : Traefik tient *:80 et *:443 (réseau host) ; godmode-firewall.service (script hors
    dépôt) jette 80 et 443 sur eth0 ; Headscale écoute 10.77.0.1:8080, DERP embarqué désactivé ; clé
    d'inscription unique expirée le 13/12
  - failles connues : sans objet avant installation

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Clients Tailscale 1.106.x sans poignée de main WireGuard (RxBytes 0) | capacité de version du client pas reconnue | Headscale avant 0.29.8 | non : 0.29.8 lu sur le VPS ; oui si la version descendait | 5 | 2 | 4 | headscale_version 0.29.8, jamais moins | tests/test_headscale_porte_publique.py (version) | juanfont/headscale#3890, #3813 |
| 2 | Inscription en 405 ou 502 sur /ts2021 | le proxy ne relaie pas le POST `Upgrade: tailscale-control-protocol` | 0.29 et après | oui si le proxy coupait l'Upgrade ; Caddy reverse_proxy le relaie sans réglage | 5 | 2 | 3 | reverse_proxy simple, aucun réglage d'en-têtes | preuve du passage : POST Upgrade sur /ts2021 jamais 405 ni 502 | juanfont/headscale#3357, doc reverse-proxy |
| 3 | Inscription en 500 derrière Cloudflare (nuage orange ou tunnel) | Cloudflare retire l'Upgrade du POST | toutes | oui si le DNS était proxifié | 5 | 2 | 2 | hs.n4yc0.digital en DNS seulement (nuage gris) | preuve du passage : pas d'en-tête cf-ray | juanfont/headscale#2379, #3287 ; caddyserver/caddy#5412 |
| 4 | Changer server_url casse ou réinscrit les nœuds déjà inscrits | aucune procédure officielle | toutes | oui si server_url changeait | 4 | 3 | 4 | server_url inchangé (10.77.0.1:8080) ; seuls les portables utilisent l'adresse publique en --login-server | tests/test_headscale_porte_publique.py (server_url absent des réglages imposés) | aucune issue ni doc trouvée (lu le 19/12) |
| 5 | Caddy ne démarre pas : 80 ou 443 déjà pris | Traefik tient *:80 et *:443 | toutes | oui | 5 | 5 | 1 | http_port et https_port hors de 80 et 443, default_bind sur l'adresse publique seulement, redirections coupées | tests/test_headscale_porte_publique.py (Caddyfile) | lu sur le VPS ; doc options |
| 6 | Certificat jamais obtenu : défi HTTP-01 sur le 80, fermé au public | 80 jeté sur eth0 et tenu par Traefik | toutes | oui | 4 | 4 | 2 | défi HTTP coupé (disable_http_challenge), défi TLS-ALPN-01 par le 443 redirigé vers https_port | preuve : curl https://hs.n4yc0.digital/health, certificat valide | doc Caddy (TLS-ALPN avec port redirigé) |
| 7 | Clients qui essaient HTTP/3 sur UDP 443, injoignable ; double liaison h3 avec default_bind | Alt-Svc h3 annoncé ; UDP 443 pas redirigé | 2.10 et après | oui | 2 | 3 | 3 | servers protocols h1 h2 (HTTP/3 coupé, raison : seul TCP 443 est redirigé) | tests/test_headscale_porte_publique.py (Caddyfile) | caddyserver/caddy#8412, #5692 |
| 8 | Panique de Caddy quand une connexion upgradée dure plus que write_timeout | flush différé sur connexion détournée | ouverte | oui si write_timeout était posé (les sessions Noise restent ouvertes) | 4 | 2 | 4 | aucun write_timeout | tests/test_headscale_porte_publique.py (Caddyfile) | caddyserver/caddy#8151 |
| 9 | Porte publique restée ouverte quand Caddy est arrêté, ou fermée après un redémarrage du VPS | règle DNAT posée à la main, pas liée à Caddy | notre rôle | oui sans lien | 3 | 3 | 3 | DNAT posé par ExecStartPre et retiré par ExecStopPost du complément systemd de caddy.service | tests/test_headscale_porte_publique.py (complément) | lu sur le VPS (godmode-firewall.service ne connaît que le filtre) |
| 10 | `preauthkeys create --user empire` refusé | --user ne prend que l'identifiant numérique | 0.26 et après | oui | 3 | 5 | 1 | --user 1 (identifiant lu le 19/12) | tests/test_headscale_porte_publique.py (commande) | juanfont/headscale#2602 |
| 11 | Nœud tagué qui ne revient pas avec une clé déjà utilisée | clé non réutilisable | 0.27 et après | oui si clé à usage unique | 3 | 3 | 3 | clé réutilisable, sans tag, 24 h | à écrire | juanfont/headscale#3371, #3370 |
| 12 | Ubuntu 26.04 : après un redémarrage, tailscale0 sans adresse, table 52 vide, « Link not found » | second tailscaled qui retire les adresses du tun | client 1.104.7 rapporté | oui : portables en 26.04 | 4 | 3 | 3 | aucun réglage connu ; preuve après redémarrage, `systemctl restart tailscaled` sinon | à écrire (tailscale ip -4 après redémarrage) | tailscale/tailscale#21904, #22387 |
| 13 | apt cassé : conflit Signed-By entre tailscale.list et la source deb822 | ancienne source laissée | artis3n 1.x | non sur des portables vierges (aucun tailscale.list) | 3 | 1 | 2 | lecture de /etc/apt/sources.list.d avant le passage | à écrire | artis3n/ansible-collection-tailscale#116 |
| 14 | `tailscale up` refuse de tourner au 2e passage | flags non gardés d'un passage à l'autre | toutes | oui | 3 | 4 | 2 | tous les flags dans tailscale_args à chaque passage, jamais l'authkey ni les tags | tests/test_headscale_porte_publique.py (tailscale_args des portables) | artis3n#30, README |
| 15 | Premier passage en échec sur les faits whois « peer not found » | lecture juste après la jonction | artis3n 1.2.x (ouverte) | oui possible | 2 | 3 | 2 | relancer le même passage une fois (idempotent) | sans objet | artis3n#128 |
| 16 | MagicDNS garde l'ancien nom d'un nœud réinscrit | GivenName pas mis à jour | ouverte | oui si un portable changeait de nom | 2 | 2 | 3 | --hostname empire-ia-portableN dès la 1re inscription ; headscale nodes rename sinon | à écrire | juanfont/headscale#3432 |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
| 2026-12-19 22:52Z | portable2 : « Clé d'inscription Headscale lue sur le VPS » en échec, File not found, alors que la clé existait sur le VPS | ansible_host (192.168.0.98) passé en variable de ligne de commande dans la commande : les variables -e s'imposent à tous les hôtes, délégation comprise ; le slurp délégué au VPS s'est connecté à portable2 (reproduit : `ansible vps ansible_host (192.168.0.98) passé en variable de ligne de commande` joint 192.168.0.98) | adresse du réseau local dans host_vars/empire-ia-portable2.yml ; garde connexion_jamais_en_extra_vars, test test_connexion_jamais_en_extra_vars |
