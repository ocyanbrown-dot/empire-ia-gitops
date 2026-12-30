"""Réveil du 30/12 06:38Z (issue 724) : AucuneAvanceeVaArriver, simple préavis, a réveillé Hermes sans panne (tout commit
fusionné était appliqué) et renvoyé comme nouveau le ticket CPU du VPS, en feu depuis le 29/12. Rouge sur main : aucune
sous-route pour ces deux alertes."""
from test_alertes_gitops_groupe import route_generale_de_hermes, sous_routes


def test_le_preavis_ne_reveille_pas_hermes_mais_part_sur_ntfy():
    preavis = sous_routes("AucuneAvanceeVaArriver")
    assert len(preavis) == 1 and preavis[0]["receiver"] == "silence"
    assert route_generale_de_hermes()["continue"] is True  # la dernière route, ntfy, le reçoit encore
    # Une heure sans avancée réveille toujours Hermes.
    suite = sous_routes("AucuneAvanceeDepuis1h")
    assert len(suite) == 1 and "receiver" not in suite[0]


def test_le_ticket_du_vps_a_son_groupe_la_page_reste_commune():
    ticket = sous_routes("SloBudgetEauVpsSous55", severity="ticket")
    assert len(ticket) == 1 and "receiver" not in ticket[0]
    assert sous_routes("SloBudgetEauVpsSous55", severity="page") == []
    assert sous_routes("SloBudgetEauTourSous85", severity="ticket") == []
