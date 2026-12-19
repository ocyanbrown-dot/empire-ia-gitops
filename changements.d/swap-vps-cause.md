### Intégration : cause du swap du VPS lue en direct, sans le vider

- Coordination 19/12 04:46Z : swap du VPS à 86 %, cause à lire (pas à supposer), ne pas vider à la main.
- swap_cause.py (rôle atop, déjà joué sur la tour) tourne aussi sur le VPS, en lecture seule, sans root, toutes les
  5 min avec le relevé de la cause du CPU : qui tient le swap (VmSwap de /proc) et quand il s'est rempli (atopsar des
  3 derniers jours) -> etat/swap_vps.txt.
