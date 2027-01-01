## #30 réconciliateur-webhook : sondes sous GitOps + SLO de travail → niveau 5 EN SERVICE — FOCUS points 5 et 6

Le module #30 (adnanh/webhook « réconciliateur ») est un actionneur MAPE-K Execute alerte-driven VIVANT : l'alerting
de Gatus POSTe sur 127.0.0.1:9077 et `runbook.py` remédie l'unité en panne puis repointe la sonde verte, de bout en
bout. Il tournait mais ses deux sondes (`reconciliateur-webhook` = vie du port 9077, `test-reconciliateur` = essai de
bout en bout quotidien) étaient écrites à la MAIN hors du dépôt → trou de « une seule réalité » (FOCUS point 5).

- `roles/gatus_preuves/templates/reconciliateur.yaml.j2` : le fichier conf.d passe sous GitOps, contenu IDENTIQUE au
  live (rechargement Gatus sans effet, aucune sonde dupliquée). Ajouté à `gatus_fichiers_geres` et au commit du rôle.
- `slo/reconciliateur.yaml` : objectif Sloth `reconciliateur-travail` sur le RÉSULTAT métier (test-reconciliateur vert
  = la boucle a bien remédié), plus `reconciliateur` dans `verite_slo` (sinon l'objectif est élagué).
- Fiche 30 : `preuve.travail.sloth` et `preuve.canari.promql` posées sur la vraie sonde → le module monte vers 5 EN
  SERVICE (FOCUS point 6). Complément du veilleur #590 (scan proactif) : celui-ci est réactif aux alertes. En passant la sonde sous GitOps avec
un contenu identique, la fausse descente à 2 au rechargement de Gatus (#992) ne peut plus venir d'un fichier orphelin.

Refs #459
