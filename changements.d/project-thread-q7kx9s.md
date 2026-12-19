- compte_modules.py (compteur maison de la charte v1) retiré : les niveaux se lisent dans Prometheus seulement
  (empire:module:niveau, 30 s) ; suivi_pieces.py y lit le niveau du remplaçant. Fin des deux chiffres (18 contre 14). FOCUS point 4 et 5, [R-22].
- FOCUS point 6 : passages GitOps en code 2 depuis 18:48Z (commits 0fc4562 et 46847ce) : nomad job plan refusait
  canari-nomad (journaux de 100 Mo par défaut pour un disque de 10 Mo). Bloc logs posé, panne C7 dans
  docs/erreurs_connues/nomad.md, test de classe tests/test_nomad_logs_disque.py sur tous les jobs (Refs #238).
