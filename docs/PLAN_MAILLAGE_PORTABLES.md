# Plan : maillage EN SERVICE et portables Ubuntu clients Nomad (19/12)

Demande d'Ocyan (19/12 ~20:40Z) : mettre le maillage (Headscale + Tailscale) EN SERVICE selon la charte et faire entrer
empire-ia-portable1, 2 et 3 (Ubuntu Server 26.04, SSH actif, réseau local, portable1 en 192.168.0.59) comme clients
Nomad, en mode poussé depuis la tour, et rien d'autre ; le portable Windows EliteBook (Ubuntu de WSL2) aussi si son
Linux est joignable. Oui d'Ocyan déjà donné : Caddy public sur le VPS (443) devant Headscale, nom hs.n4yc0.digital,
pour que les portables s'enrôlent. Plafond CPU des portables : 90 %, aucune limite du VPS ne s'y applique.
FOCUS point 3 (l'eau : chaque nouvel appareil reçoit sa part) et point 6 (modules EN SERVICE selon la charte).

## 0. État lu avant le plan (pas une estimation)

Prometheus de la tour (http://localhost:9095, empire:module:niveau), lu le 19/12 à 20:42:28Z :

| n° | module | niveau | ce qui manque pour 5 |
|---|---|---|---|
| 37 | Headscale 0.29.8 | 4 | preuve 5 verte depuis 19:54Z sans trou ; empire:preuve:stable demande 108 mesures sur 1 h (99 à 20:43Z) |
| 38 | Tailscale (client) | 4 | même cas que 37 (objectif Sloth maillage-joignable) |
| 14 | Collection artis3n.tailscale 1.2.1 (rôle machine) | 1 | aucune preuve 2, 3 ou 4 publiée ; sonde tailscale-client-code jamais posée |
| 42 | HashiCorp Nomad | 4 | preuve 5c (canari-nomad) à 0 |
| 43 | Node pool Nomad « portable » | 1 | aucune preuve publiée (sonde portable-secteur à poser) |

Lu sur les machines le 19/12 entre 20:42Z et 21:00Z :
- Réseau local de la tour (192.168.0.0/24) : un seul Ubuntu répond en SSH, 192.168.0.59 (OpenSSH 10.2p1
  Ubuntu-2ubuntu3.8), clé SSH de la tour refusée pour « ocyan » (publickey et password offerts). 192.168.0.100 (dropbear
  2013) et 192.168.0.222 (IPSSH) ne sont pas des Ubuntu. portable2 et portable3 : éteints ou hors de ce réseau.
- Headscale : v0.29.8, server_url et listen_addr http://10.77.0.1:8080 (adresse WireGuard, joignable seulement par wg0),
  DERP embarqué désactivé, une seule clé d'inscription (réutilisable), expirée depuis le 13/12.
- Port 443 du VPS : déjà tenu par Traefik (réseau host, *:443 et *:80), qui route déjà
  headscale.srv1928513.hstgr.cloud vers Headscale (relais socat headscale-proxy). Le pare-feu du VPS (iptables-nft, hors
  dépôt) jette 80, 443 et 22 sur eth0 ; seul WireGuard (51820/udp) est ouvert au public. Traefik obtient ses certificats
  par le défi HTTP-01 (port 80), fermé au public.
- DNS : n4yc0.digital est chez Cloudflare (dina, roan) ; hs.n4yc0.digital n'existe pas (NXDOMAIN).
- Dépôt officiel Tailscale : pkgs.tailscale.com/stable/ubuntu/resolute (26.04) publié (HTTP 200).
- La tour n'a aucun identifiant GitHub ; gh est connecté sur le VPS (branche, issue et PR passent par lui).
- Ubuntu de WSL2 de l'EliteBook (portable_linux) : déjà dans l'inventaire, client et serveur Nomad, s'applique lui-même
  (gitops_racine) ; aucun contrôleur ne le joint par SSH (le port 22 de 100.64.0.3 est celui de Windows).

## 1. Étapes jusqu'au niveau 5, chacune avec ses erreurs connues et leur correctif

Sources des erreurs : issues officielles (juanfont/headscale, tailscale/tailscale, hashicorp/nomad,
artis3n/ansible-collection-tailscale) et la base d'erreurs connues du dépôt (docs/erreurs_connues/, KEDB). Le détail par
issue est dans docs/erreurs_connues/headscale_serveur.md, écrit avant toute installation ([R-15]).

### Étape A. Préalables d'Ocyan (personne d'autre ne peut les faire)
1. Nom d'utilisateur des portables, et clé SSH de la tour posée par Ocyan lui-même dans le terminal
   (`ssh-copy-id -i ~/.ssh/id_ed25519.pub <utilisateur>@192.168.0.59`) : son mot de passe n'est jamais tapé dans le chat.
2. sudo : Ocyan tape lui-même le mot de passe à l'invite de `ansible-playbook ... -K` (même règle que les plays root de
   la tour, site.yml « lancés à la main avec -K »).
3. portable2 et portable3 allumés sur ce réseau, ou leur adresse donnée.

Erreurs connues : clé de l'hôte qui change à la réinstallation d'un portable (StrictHostKeyChecking) : known_hosts propre
à ces portables, relu par ssh-keyscan avant le premier passage ; `sudo` qui demande un TTY : -K d'Ansible, pas de
NOPASSWD posé dans le dos d'Ocyan.

### Étape B. Base d'erreurs connues avant l'installation ([R-15])
docs/erreurs_connues/headscale_serveur.md (rôle d'avant [R-15] qui installe un nouveau module, Caddy) et la section
Tailscale client des portables. Rien n'est installé avant que ce fichier soit commité.

### Étape C. Porte publique de Headscale : hs.n4yc0.digital sur le 443 du VPS
1. Enregistrement DNS A hs.n4yc0.digital vers 2.25.133.145, DNS seulement (nuage gris) : Headscale ne marche pas derrière
   le proxy de Cloudflare (README du dépôt).
2. Caddy (paquet officiel, dépôt apt de caddyserver) sur le VPS, rôle headscale_serveur : `reverse_proxy 10.77.0.1:8080`,
   certificat Let's Encrypt par le défi TLS-ALPN-01 (443 seulement, rien à ouvrir sur 80).
3. Conflit de port : Traefik tient déjà *:443 (ntfy, godmode, headscale.srv1928513.hstgr.cloud). Ne rien retirer sans le
   oui d'Ocyan, donc Caddy écoute sur 2.25.133.145:8443 et une règle DNAT d'iptables ne renvoie que le 443 arrivant par
   eth0 vers 8443. Traefik garde wg0:443 et ses routes intactes. La règle « drop 443 sur eth0 » ne voit plus ce trafic
   (le DNAT passe avant le filtre INPUT) ; 80 et 22 restent fermés au public.
4. Preuve : depuis le portable (réseau local, donc par Internet), `curl https://hs.n4yc0.digital/health` répond
   `{"status":"pass"}` avec un certificat valide.

Erreurs connues : voir la section « Erreurs connues par étape » ci-dessous (C).

### Étape D. Clé d'inscription neuve
`headscale preauthkeys create --user 1 --expiration 24h` (réutilisable pour les 3 portables, puis expirée seule),
écrite dans maillage_cle_fichier (VPS, droits 600, jamais dans Git), lue par slurp délégué au VPS (fait maillage_cle_lue).

### Étape E. Inventaire et réglages (commit, avant tout passage)
- inventory/hosts.yml : empire-ia-portable1, 2, 3 dans portables_ubuntu, maillage et nomad_clients (jamais
  nomad_serveurs : un portable qui dort ferait perdre le quorum Raft, nomad.md S2).
- group_vars/portables_ubuntu.yml : tailscale_args avec `--login-server=https://hs.n4yc0.digital` ;
  nomad_machine: portables_ubuntu.
- roles/eau/defaults/main.yml : eau_plafonds_pct reçoit portables_ubuntu: 90 (seule source, [F-26]) ; FOCUS [F-18],
  RAPPELS [R-12], la règle CI des plafonds et leurs tests suivent dans le même commit.
- site.yml : play « Tailscale sur les portables Ubuntu » (artis3n.tailscale.machine), hosts portables_ubuntu, tags
  [root, maillage]. Le play commenté des appareils déjà inscrits reste commenté.

### Étape F. Poussée du maillage, machines nouvelles seulement
1. `ansible-playbook -i inventory/hosts.yml site.yml --tags maillage --limit vps` : seulement pour la porte publique
   (Caddy, DNAT) et la clé ; sans elle les portables ne peuvent pas joindre Headscale. Aucun autre rôle du VPS.
2. `ansible-playbook -i inventory/hosts.yml site.yml --tags maillage --limit empire-ia-portable1[,2,3] -K`.
3. Lire l'adresse 100.64.x.y donnée par Headscale à chaque portable ; host_vars/empire-ia-portableN.yml reçoit
   maillage_ip et ansible_host (adresse du maillage) ; commit.

### Étape G. Poussée de Nomad client (et eau), machines nouvelles seulement
`ansible-playbook -i inventory/hosts.yml site.yml --tags nomad --limit empire-ia-portable1[,2,3] -K` : agent Nomad
client (classe portable, secteur seulement par ConditionACPower, réserve = 10 % du CPU) et alimentation_portable (couvercle
fermé sur le secteur). Deux passages : au premier, l'agent ne tourne pas encore et la réserve est celle de repli
(docs/erreurs_connues/nomad.md, 19/12 21:30Z) ; le second la calcule sur cpu.totalcompute. Le tag eau ne pose rien sur un portable (le rôle eau tourne sur le VPS) : le plafond passe par la
réserve du client Nomad. Les métadonnées dynamiques (maillage_ip) sont posées par le play « Jobs Nomad » du VPS au
prochain ansible-pull, après la fusion.

### Étape H. Preuve et lecture du niveau
- `nomad node status` : chaque portable ready ; `nomad node status -verbose` : reserved cpu = 10 % de sa capacité.
- `tailscale ping` de la tour vers chaque portable, et nom MagicDNS.
- Niveaux 37, 38, 14, 42, 43 relus dans Prometheus avec l'heure, et rapportés tels quels.

## 1 bis. Erreurs connues par étape, avec leur correctif

Lues le 19/12 (recherche par l'API GitHub dans les issues officielles, plus docs/erreurs_connues/ du dépôt). « non
trouvé » veut dire : aucune issue officielle trouvée, pas « aucun risque ».

C. Porte publique (Headscale derrière Caddy)
- juanfont/headscale#3890, #3813 : clients Tailscale 1.106.x sans poignée de main WireGuard avec Headscale avant 0.29.8.
  Correctif : Headscale ≥ 0.29.8. Lu sur le VPS : v0.29.8, rien à faire ; ne jamais descendre de version.
- juanfont/headscale#3357 et doc officielle reverse-proxy : /ts2021 passe en POST avec
  `Upgrade: tailscale-control-protocol` ; un proxy qui ne relaie pas l'Upgrade casse l'inscription. Correctif : Caddy
  `reverse_proxy` le relaie sans réglage ; test : `curl -X POST -H 'Upgrade: tailscale-control-protocol'` sur
  /ts2021 doit répondre 101 ou 4xx de Headscale, jamais 502 ni 405.
- juanfont/headscale#2379, #3287 : le proxy de Cloudflare (nuage orange) ou un tunnel retire l'Upgrade, d'où 500.
  Correctif : enregistrement DNS en nuage gris ; test : la réponse ne porte pas l'en-tête `cf-ray`.
- juanfont/headscale#3346 : « Unable to connect to the coordination server » derrière un proxy après la 0.29.
  Correctif : guide de proxy à jour ; aucun fail2ban/CrowdSec devant le 443 ; relancer tailscaled sur le client.
- Doc officielle (pas d'issue) : gRPC jamais derrière le proxy (reste sur 127.0.0.1:50443) ; `trusted_proxies` posé
  pour l'adresse de Caddy ; `tls_cert_path` vide (TLS terminé par Caddy). DERP embarqué désactivé chez nous : rien à
  exposer en UDP 3478.
- Changer server_url avec des nœuds déjà inscrits : aucune issue ni doc officielle ne décrit la procédure. Correctif
  choisi : server_url NE CHANGE PAS (http://10.77.0.1:8080, vps, tour et portable inchangés) ; seuls les portables
  utilisent `--login-server=https://hs.n4yc0.digital`. Essayé d'abord sur portable1 seul, avant 2 et 3.
- Conflit du 443 avec Traefik (lu sur le VPS, docs/erreurs_connues/ n'en parle pas) : Caddy sur 8443 avec DNAT de
  eth0:443, ou décision d'Ocyan (étape A).

D. Clé d'inscription
- juanfont/headscale#2602 : depuis 0.26, `preauthkeys create --user` ne prend que l'identifiant numérique. Correctif :
  `--user 1` (utilisateur « empire », lu le 19/12).
- juanfont/headscale#3371, #3370 : un nœud tagué qui se déconnecte ne revient pas avec une clé déjà utilisée.
  Correctif : clé réutilisable, sans tag, 24 h.
- Lu sur le VPS : la seule clé existante a expiré le 13/12. Correctif : clé neuve à l'étape D, jamais l'ancienne.

E/F. Tailscale sur Ubuntu 26.04 par artis3n.tailscale.machine
- tailscale/tailscale#21904 (commentaire Ubuntu 26.04.1, client 1.104.7) et #22387 : après un redémarrage, tailscale0
  sans adresse, table 52 vide, « Link not found ». Correctif : `systemctl restart tailscaled` ; preuve après le
  passage : `tailscale ip -4` rend une adresse 100.64.x.y, et un redémarrage de portable1 est vérifié une fois.
- artis3n/ansible-collection-tailscale#116 : ancien tailscale.list laissé à côté du deb822, conflit Signed-By, apt
  cassé. Correctif : portables vierges (aucun tailscale.list) ; test avant passage : `ls /etc/apt/sources.list.d/`.
- artis3n#30 et README : les flags de `tailscale up` ne sont pas gardés d'un passage à l'autre. Correctif : tous les
  flags dans tailscale_args à chaque passage, jamais `--authkey` ni les tags dedans (artis3n#49 : tags en liste).
- artis3n#128 : premier passage en échec sur les faits whois « peer not found » juste après la jonction. Correctif :
  relancer le même passage une fois (idempotent), jamais tout le playbook.
- artis3n#84 : la vraie erreur cachée par no_log. Correctif : `insecurely_log_authkey: true` seulement le temps d'un
  débogage, jamais commité.
- juanfont/headscale#3432 : nœud réinscrit sous un autre nom, MagicDNS garde l'ancien. Correctif : noms
  empire-ia-portableN dès la première inscription (--hostname), `headscale nodes rename` sinon.
- Dépôt apt : pkgs.tailscale.com/stable/ubuntu/resolute lu en HTTP 200 le 19/12 (aucune issue pour 26.04).

G. Client Nomad sur les portables
- Dépôt apt de HashiCorp : dists/resolute lu en HTTP 200 le 19/12 (le rôle prend distribution_release).
- docs/erreurs_connues/nomad.md S1, S2 : un portable serveur ferait perdre le quorum Raft quand il dort. Correctif :
  clients seulement, groupe nomad_serveurs inchangé (impair, test nomad_serveurs_impair).
- docs/erreurs_connues/alimentation_portable.md ligne 1 : API de Nomad appelée sur 127.0.0.1 quand le cache des faits
  n'a pas tailscale0. Correctif déjà posé : gather_subset [min, network] ; ici, le maillage passe avant Nomad.
- tailscale0 absent au démarrage, avant que tailscaled soit prêt (bind_addr = GetInterfaceIP "tailscale0") : aucune
  issue exacte (voisines hashicorp/nomad#8169, #20562). Correctif : complément systemd natif pour la classe portable,
  `After=tailscaled.service` et `Wants=tailscaled.service` ; l'unité officielle relance Nomad en cas d'échec.
- hashicorp/nomad#28844, #28866 (ouvertes, déc. 2026) : un portable qui revient après disconnect.lost_after voit la
  copie de remplacement tourner à côté de l'originale. Correctif : aucun job n'utilise encore disconnect ; à poser
  avant le premier job placé sur un portable.
- hashicorp/nomad#28670 et nomad.md 17 : reserved.cores ne baisse pas totalcompute. Correctif déjà en place : la
  réserve est en MHz (reserved.cpu), jamais en cœurs.
- hashicorp/nomad#27961 : « Permission denied » pour les jobs node_pool « all » en 2.0.1, corrigé en 2.0.2. Nous : 2.1.1.
- Pool « portable » : aucun job de nomad/jobs ne vise ce pool (lu le 19/12, 0 sur 25) ; un portable du pool
  « portable » ne reçoit donc aucun travail. Question à Ocyan (étape A).
- ConditionACPower : unité sautée sans échec, pas relancée seule au retour du secteur (sémantique systemd, pas
  d'issue). Correctif déjà posé : règle udev qui relance nomad au branchement.

Ubuntu de WSL2 (EliteBook)
- microsoft/WSL#41443 (réponses d'un adaptateur TUN côté Windows perdues avant WSL), #41419 (MTU), #12747 (réseau
  perdu après hibernation : `wsl --shutdown`) ; docs/erreurs_connues/wsl.md lignes 4 à 8. Rien à pousser d'ici :
  portable_linux s'applique lui-même (gitops_racine), aucun contrôleur ne le joint par SSH ; son état se lit dans Nomad.

## 2. Ce que ce lot ne fait pas (rien d'autre)
- Aucun rôle hors maillage, nomad et eau ; aucun passage de tout le playbook ; rien du module LiteLLM.
- Les portables ne deviennent ni cibles de maillage_preuve ni du ping blackbox (icmp_maillage) dans ce lot : un portable
  débranché qui s'endort ferait passer Headscale et Tailscale en DÉGRADÉ. À trancher par Ocyan après la mise en service.
- Module 14 (artis3n) et 43 (pool portable) : aucune sonde n'existe ; leur niveau 5 demande un lot à part.
