# Intégration : le portable Windows mesuré dans l'eau (windows_exporter officiel)

- Ocyan 18/12 14:25Z : « Mon portable est prêt à avoir de la charge CPU ». L'eau ne mesurait que le VPS et la tour :
  le portable ne pouvait ni être vu ni prouver qu'il prend de la charge.
- Test rouge d'abord (F-16, R-07) : tests/test_eau_portable.py échoue sur main (texte de windows_exporter illisible,
  aucune règle sur une machine attendue absente), passe sur la tête.
- Correctif : eau_mesure.py lit aussi prometheus-community/windows_exporter (★3,6k) : windows_cpu_time_total,
  windows_memory_physical_total_bytes et available_bytes, windows_pagefile_limit_bytes et free_bytes (swap) ;
  juger_presence() rend eau-ecart rouge tant qu'une machine de eau_machines_attendues (vps, tour, portable) manque.
- Rôle portable_windows : installeur MSI officiel 0.32.1 vérifié par sha256sums.txt, collecteurs cpu, memory,
  pagefile, os, system, logical_disk, net, port 9182 ouvert au seul VPS (100.64.0.1). Échec = écrit dans le passage,
  et l'eau dit « portable non mesuré ».
- Rôles rejoués : eau (VPS), portable_windows (portable, par la tour contrôleur), verite si besoin.
