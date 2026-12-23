## 23/12 00:35Z : verite, les alertes GitOps ont leur propre groupe vers Hermes (FOCUS point 2)

ansible-pull est arrêté ([D-29]), ses alertes restent en feu. Alertmanager les gardait dans le même groupe que toutes les
autres : chaque alerte nouvelle les renvoyait à Hermes comme nouvelles. Une sous-route de la route générale de Hermes leur
donne un groupe à part ; récepteur, délais et envoi à ntfy inchangés. Pas encore posé sur la tour : ansible-pull étant
arrêté, il faut une poussée manuelle du rôle verite. Test : tests/test_alertes_gitops_groupe.py. Refs #724.
