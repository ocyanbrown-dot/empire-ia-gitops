# ntfy : une coupure de quelques secondes du cluster Nomad ne le remplace plus

FOCUS point 3. Refs #796, #423. Le 01/01 vers 18:17Z, pendant le redémarrage de Nomad sur portable3 (le chef) et portable2,
Nomad a remplacé l'allocation de ntfy sur le VPS. Le témoin Prefect de 18:17Z a envoyé son alerte à ce moment-là : elle n'est
pas arrivée (sondes canari-prefect-automation et slo-prefect-automations rouges). Gatus et LiteLLM, qui ont le bloc officiel
`disconnect` (#855), ont gardé leurs allocations. Même bloc ici (`lost_after = "10m"`, `replace = false`), test
tests/test_ntfy_disconnect.py. Pas encore observé sur ntfy pendant une vraie coupure. Retour : annuler ce commit.
