## Intégration : sondes hermes-regles, charte-chargee et eau rouges à vie, issue #35 (coordinateur 17/12 20:46Z)

- Cause : gatus_pointer.sh (fichier du VPS, hors dépôt) poste sur battements_<nom>. hermes-regles et charte-chargee
  étaient déclarées en group hermes, eau-vps-sous-25 et eau-ecart en group eau : chaque pointage tombait en 404 et
  Gatus les mettait au rouge (« no update received »), alors qu'ansible-pull et eau_mesure.py pointaient bien.
- Correction : les quatre sondes passent en group battements (roles/gatus_preuves, roles/eau). Les noms ne changent
  pas (compte_modules.py les trouve par nom).
- Garde : ci/verifs.sh refuse une sonde pointée par ce pointeur et déclarée hors des groups qu'il sert (battements,
  chaine). Essayé : remettre eau-ecart en group eau ou hermes-regles en group hermes est refusé.
