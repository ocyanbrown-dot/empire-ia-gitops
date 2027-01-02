### verite : les SLO à cause connue ne reviennent plus à Hermes avec chaque alerte nouvelle (FOCUS point 2)

- Réveil du 31/12 05:31Z : `SloBudgetAgentgatewayAppelsGlm`, en feu sans coupure depuis 03:55Z et déjà expliquée (#706),
  est revenue comme nouvelle. #979 avait mis à part les sondes Gatus de GLM, aide et Renovate, pas leurs alertes Sloth.
- GLM, agentgateway, aide, Renovate et onWatch ont leur propre groupe. Elles restent rouges et partent toujours à Hermes et
  à ntfy. Refs #724.
- Preuve : tests/test_alertes_slo_connues_groupe.py.
