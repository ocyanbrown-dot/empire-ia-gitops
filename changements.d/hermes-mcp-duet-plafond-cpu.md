### masque_connecteur : plafond de CPU sur mcp-duet.service

- FOCUS point 3. mcp-duet.service, hors Nomad et sans limite, passe de 0,1 % à 25-30 % du VPS pendant 3 à 4 min et a
  poussé la machine au-dessus de 55 % le 30/12 à 14:52Z et 15:18Z (SloBudgetEauVpsSous55). CPUQuota de 40 % d'un cœur
  (20 % du VPS), en complément systemd, sans redémarrer le connecteur. Test pytest rouge avant, vert après. Refs #254.
