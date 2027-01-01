# Erreurs connues : crowdsec (crowdsecurity/crowdsec et son videur de pare-feu crowdsec-firewall-bouncer)

Base d'erreurs connues (Known Error Database, ITIL 4) écrite AVANT l'installation, selon docs/RAPPELS.md [R-15] et
docs/PLAN_MISE_EN_SERVICE.md section 5.1. Une ligne par panne qui peut nous toucher. CrowdSec DÉCIDE des adresses à
bloquer (journaux SSH et web) ; le videur de pare-feu nftables APPLIQUE la décision. Falco, lui, ne fait que voir (351).

- Version figée : aucune épinglée (dépôt apt officiel packagecloud, suivi par Renovate plus tard) ; agent v1.8.x, videur
  crowdsec-firewall-bouncer v0.0.3x ; les métriques de pare-feu demandent l'agent >= 1.6.3 et le videur >= 0.0.30
- Lu le : 01/01 (heure de Toronto), par : session fleet-crowdsec-351
- Sources lues :
  - doc officielle : page d'installation Linux (docs.crowdsec.net/u/getting_started/installation/linux/), page du videur
    de pare-feu (docs.crowdsec.net/u/bouncers/firewall/), cscli decisions add / delete (docs.crowdsec.net, v1.8)
  - dépôt apt : packagecloud.io/crowdsec/crowdsec (clé .../gpgkey, suite « any », composant « main »)
  - failles connues : Trivy (scan quotidien, job Nomad trivy) une fois le paquet posé

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | dépôt apt refusé sur une machine neuve (« python3-debian is not installed ») | ansible.builtin.deb822_repository demande python3-debian | toutes | oui, sur toute machine neuve (déjà vu pour falco et HashiCorp le 19/12) | 3 | 2 | 1 | install_python_debian: true (option officielle du module) | passage root qui échoue sur le dépôt | panne connue partagée (falco.md ligne 8) |
| 2 | videur installé avant l'agent : pas d'API locale, le postinst n'enregistre pas le bouncer, clé api_key vide | le postinst du videur appelle cscli, absent ou sans API si l'agent n'est pas là | toutes | non : le rôle installe et démarre l'agent AVANT le videur (ordre voulu) | 3 | 3 | 2 | agent crowdsec installé + service démarré avant le paquet du videur | canari rouge (adresse jamais bloquée) | doc videur (le script appelle « cscli bouncers add ») |
| 3 | config du videur écrasée, clé api_key perdue | un rôle qui templerait tout le fichier effacerait la clé écrite par le postinst | notre rôle si on templait | non : le rôle NE TOUCHE PAS /etc/crowdsec/bouncers/crowdsec-firewall-bouncer.yaml (paquet « -nftables » : mode nftables par défaut) | 4 | 2 | 2 | aucun template de la config du videur | canari rouge | revue du rôle |
| 4 | mauvais paquet de videur (iptables) sur une machine en nftables : blocage non appliqué | deux paquets existent (-iptables, -nftables) | toutes | non : on installe explicitement crowdsec-firewall-bouncer-nftables | 3 | 2 | 2 | paquet -nftables nommé en dur | canari rouge | doc videur (choix du backend) |
| 5 | l'ensemble/table nftables porte un autre nom que prévu : le canari ne trouve pas l'adresse | nom d'ensemble non documenté en managed mode, peut varier | videur | non : le canari scanne les tables crowdsec PUIS tout le ruleset (nft list ruleset), sans supposer le nom de l'ensemble | 2 | 3 | 3 | canari robuste au nom exact (repli sur le ruleset entier) | canari rouge à tort évité (repli) | revue du canari ; doc firewall (nom non précisé) |
| 6 | canari : la décision n'est pas encore appliquée quand on regarde (course) | le videur tire les décisions à sa fréquence (update_frequency, ~10 s) | toutes | oui si on regardait une seule fois | non avec la boucle | 2 | 3 | 2 | le canari attend jusqu'à 60 s (poll toutes les 3 s), ce qui EST l'objectif mesuré | canari rouge (vrai dépassement) | doc videur (update_frequency) |
| 7 | l'adresse canari bloque un vrai client | on choisirait une adresse routable | toutes | non : 192.0.2.10 = TEST-NET-1 (RFC 5737), jamais routée ; ban de 2 min puis retrait | 4 | 1 | 1 | adresse RFC 5737 + suppression après mesure | revue ; RFC 5737 | choix du canari |
| 8 | le videur pose un DROP qui coupe SSH | un default-drop mal réglé | mauvaise config | non : le videur ne DROP que les adresses de ses décisions/blocklists, jamais par défaut ; SSH d'une adresse non décidée n'est pas touché | 5 | 1 | 2 | config par défaut du paquet (pas de default-drop) ; canari sur adresse de test seulement | maillage/SSH toujours joignable au passage suivant | doc videur (comportement par ensemble) |
| 9 | cscli indisponible juste après le démarrage (API locale pas prête), canari rouge au boot | l'agent met quelques secondes à lever son API | toutes | faible : la minuterie démarre 8 min après le boot et After=crowdsec.service | 2 | 2 | 2 | OnBootSec=8min, After/Wants sur crowdsec.service | canari rouge ponctuel (se répare au passage suivant) | unité du canari |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
