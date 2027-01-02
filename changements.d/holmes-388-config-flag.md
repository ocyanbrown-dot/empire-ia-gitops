## 02/01 : 388 HolmesGPT — option CLI --config-file -> --config (FOCUS point 5, Refs #1084)
- Cause racine mesuree (etat/garde_derive_holmes_canari.txt, 2027-01-01 13:40) : la CLI HolmesGPT v0.50.0 rejette `--config-file` (« No such option '--config-file'. Did you mean '--config'? ») -> rc=2, diagnostic vide, aucune serie empire_holmes_canari_* dans Prometheus -> #388 coince au niveau 1.
- Correctif : `--config-file` -> `--config` dans roles/holmes_garde/templates/holmes-garde@.service.j2 et roles/holmes_garde/tasks/main.yml.
- Test rouge->vert : tests/test_holmes_config_flag.py. Panne connue : docs/erreurs_connues/holmes_garde.md (post-installation 02/01).
