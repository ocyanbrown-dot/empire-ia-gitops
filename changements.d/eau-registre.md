## Intégration : l'eau lisible EN SERVICE (issue #115)

La fiche 328 (Prefect pull, mission de l'eau) porte maintenant sonde_slo slo-eau et sonde_sante eau-ecart : aucune ligne
du registre ne reliait l'eau à slo/eau.yaml et à ses sondes, donc l'eau ne pouvait pas lire EN SERVICE. Le statut des
modules (compte_modules.py) est relancé sur le VPS après chaque passage de la tour contrôleur.
