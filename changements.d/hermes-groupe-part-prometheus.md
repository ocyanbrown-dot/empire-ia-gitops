## 30/12 02:40Z : verite, la part CPU de Prometheus a son propre groupe vers Hermes (FOCUS point 2)

`TacheNomadAuBoutDeSaPart` sur `verite-prometheus` est en feu en continu : cause prouvée, réparation bloquée par la place
réservable sur la tour (#836, #723). Dans le groupe commun, chaque alerte nouvelle la renvoyait à Hermes comme nouvelle.
Une sous-route lui donne un groupe à part : un réveil par 24 h tant qu'elle dure sans interruption. Récepteur, délais et
envoi à ntfy inchangés ; les autres tâches Nomad restent dans le groupe commun. À retirer une fois la part relevée.
Test : tests/test_alertes_gitops_groupe.py. Refs #724.
