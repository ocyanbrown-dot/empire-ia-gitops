"""Réveil du 31/12 15:35Z (issue 17) : EauVpsVaDepasser55, simple prévision, a réveillé Hermes alors que le VPS était sous
55 %, et renvoyé avec elle deux alertes déjà traitées. Rouge sur main : aucune sous-route pour ce préavis."""
from test_alertes_gitops_groupe import route_generale_de_hermes, sous_routes


def test_le_preavis_cpu_du_vps_part_sur_ntfy_sans_reveiller_hermes():
    preavis = sous_routes("EauVpsVaDepasser55", severity="avertir", machine="vps")
    assert len(preavis) == 1 and preavis[0]["receiver"] == "silence"
    assert route_generale_de_hermes()["continue"] is True  # la dernière route, ntfy, le reçoit encore


def test_un_vrai_depassement_reveille_toujours_hermes():
    assert route_generale_de_hermes()["receiver"] == "hermes"
    assert sous_routes("SloBudgetEauVpsSous55", severity="page") == []
