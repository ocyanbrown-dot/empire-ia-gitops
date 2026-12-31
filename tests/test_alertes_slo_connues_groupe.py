"""Réveil du 31/12 05:31Z (issue 724) : la page SLO de GLM, en feu sans coupure et déjà expliquée (#706), est revenue à
Hermes comme nouvelle. #979 a donné leur groupe aux sondes Gatus de GLM, aide et Renovate, pas à leurs alertes Sloth.
Rouge sur main : aucune sous-route pour elles."""
from test_alertes_gitops_groupe import sous_routes

CONNUES = ("SloBudgetAgentgatewayAppelsGlm", "SloBudgetGlmFlashTravail", "SloBudgetAideTravail",
           "SloBudgetRenovateTravail", "SloBudgetOnwatchTravail")


def test_les_slo_a_cause_connue_ont_leur_groupe():
    for alerte in CONNUES:
        for severite in ("page", "ticket"):
            routes = sous_routes(alerte, severity=severite)
            assert len(routes) == 1, alerte
            assert "receiver" not in routes[0]  # hérité : elles partent encore à Hermes, puis à ntfy


def test_les_autres_slo_restent_dans_le_groupe_commun():
    for alerte in ("SloBudgetNomadPlacement", "SloBudgetGraphitiTravail", "SloBudgetSondesCorps", "SloBudgetGardeGlm"):
        assert sous_routes(alerte, severity="page") == [], alerte
