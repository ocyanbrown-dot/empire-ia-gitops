## Intégration : essais des fichiers du dépôt joués sur le contrôleur

Cause du code 2 de la tour (passages de 03:53, 04:04 et 04:15 ET le 18/12) : trois essais lançaient un script par
`{{ role_path }}/files/...` sur l'hôte visé. Quand la tour applique au VPS, ce chemin n'existe que sur la tour
(« No such file or directory », rc 127 et 2), donc production_flux et hermes_plugins échouaient. Ces essais ne lisent
que des fichiers du dépôt : ils tournent maintenant sur le contrôleur (`delegate_to: localhost`).
