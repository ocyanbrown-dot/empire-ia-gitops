# Intégration : MagicDNS et noms des appareils (Issue #37, point b)

Rôle headscale_serveur réaligné sur le serveur réel : il n'impose plus que dns.magic_dns et dns.base_domain
(maillage.empire), config vérifiée par headscale configtest avant de remplacer l'ancienne, puis chaque appareil prend
son nom court (vps, tour, portable) par headscale nodes rename. Le play du serveur est rallumé (tags root, maillage) :
la réconciliation root l'applique. L'ancien réglage 0.0.0.0:443 + Let's Encrypt est retiré (il aurait coupé le vrai).
