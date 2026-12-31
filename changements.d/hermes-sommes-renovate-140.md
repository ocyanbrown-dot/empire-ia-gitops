## 31/12 22:35Z : sommes SHA-256 de TruffleHog 3.101.0 et cAdvisor 0.62.0 (FOCUS point 6)

- Renovate (#140) a monté les versions sans les sommes : ansible-pull sorti en code 2 sur le VPS. Sommes officielles
  relues pour outils_utilisateur, portable_windows, prefect-worker et cadvisor ; image cAdvisor à la même version.
- Test : tests/test_renovate_couverture.py, tests/test_cadvisor_nomad.py. Refs #1021, #1022.
