## Intégration : Phoenix arrêté pour de bon sur le VPS (eau)

- Arize Phoenix, retiré sur décision d'Ocyan le 16/12 00:04 UTC (« on garde langfuse », registre 62), tournait de nouveau sur le VPS : 2,23 % de sa capacité (etat/eau_cause_vps.txt, 18/12 08:00 ET).
- Le rôle modules_retires lit maintenant aussi `modules_retires_decides_utilisateur` (host_vars) ; `phoenix.service` y est inscrit pour le VPS : arrêté, désactivé, condition systemd jamais vraie, données gardées.
- Passer par host_vars plutôt qu'inventory/ ne fait rejouer que modules_retires (inventory/ rejouerait tout, règle R-06).
