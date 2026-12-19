### Maillage : portables Ubuntu inscrits par la porte publique de Headscale, clients Nomad à 90 % (#610)

- FOCUS point 3 et point 6. Plan, état lu et erreurs connues par étape : docs/PLAN_MAILLAGE_PORTABLES.md ; base
  d'erreurs connues écrite avant l'installation : docs/erreurs_connues/headscale_serveur.md ([R-15]).
- Porte publique hs.n4yc0.digital (oui d'Ocyan au 443 public ; forme « Caddy 8443 + DNAT » choisie le 19/12) : Caddy
  officiel sur l'adresse publique du VPS, défi TLS-ALPN-01, HTTP/3 coupé ; le 443 d'eth0 lui est renvoyé par un DNAT posé
  et retiré avec caddy.service. Traefik et ses routes restent intacts ; server_url de Headscale inchangé.
- Clé d'inscription réutilisable, sans tag, 24 h, créée seulement quand la clé en place est absente ou expirée.
- empire-ia-portable1, 2, 3 dans portables_ubuntu, maillage et nomad_clients ; play « Tailscale sur les portables Ubuntu »
  (artis3n.tailscale.machine, tags root et maillage) ; pool Nomad default (choix d'Ocyan : aucun job ne vise le pool
  portable) ; Nomad démarre après tailscaled sur la classe portable.
- Plafond CPU des portables Ubuntu : 90 % (Ocyan 19/12 20:40Z), seule source eau_plafonds_pct ; FOCUS [F-18], RAPPELS
  [R-12], règle CI plafonds_eau et tests suivent.
- Preuve rouge puis vert : tests/test_headscale_porte_publique.py (9 rouges sur main, 10 verts sur la tête).
