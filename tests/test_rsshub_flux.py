"""Module 337 RSSHub jusqu'à EN SERVICE : la sonde rsshub_flux ne pousse vert que pour un flux DATÉ et FRAIS.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/rsshub_flux.py absent) et
passe ici. Vérifie la logique de fraîcheur, pas un /health : un élément récent -> vert, tout trop vieux -> rouge,
aucun élément daté -> rouge. C'est ce qui empêche un flux figé de passer pour vivant."""
import email.utils
import importlib.util
from datetime import datetime, timedelta, timezone

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/rsshub_flux.py"


def _module():
    spec = importlib.util.spec_from_file_location("rsshub_flux", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _flux(items):
    """items = [(titre, datetime|None)] -> octets d'un flux RSS minimal."""
    corps = ""
    for titre, dt in items:
        date = "<pubDate>%s</pubDate>" % email.utils.format_datetime(dt) if dt else ""
        corps += "<item><title>%s</title>%s</item>" % (titre, date)
    return ("<rss version=\"2.0\"><channel><title>t</title>%s</channel></rss>" % corps).encode()


MAINTENANT = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)


def test_frais_vrai_si_un_element_recent():
    m = _module()
    xml = _flux([("recent", MAINTENANT - timedelta(hours=2)),
                 ("vieux", MAINTENANT - timedelta(hours=50))])
    frais, raison = m.frais_dans_la_fenetre(xml, maintenant=MAINTENANT, fenetre_h=24)
    assert frais is True, raison


def test_stale_faux_si_tout_trop_vieux():
    m = _module()
    xml = _flux([("vieux", MAINTENANT - timedelta(hours=48))])
    frais, raison = m.frais_dans_la_fenetre(xml, maintenant=MAINTENANT, fenetre_h=24)
    assert frais is False, raison


def test_vide_faux_si_aucun_element_date():
    m = _module()
    frais, _ = m.frais_dans_la_fenetre(_flux([("sans-date", None)]), maintenant=MAINTENANT, fenetre_h=24)
    assert frais is False
    frais2, _ = m.frais_dans_la_fenetre(_flux([]), maintenant=MAINTENANT, fenetre_h=24)
    assert frais2 is False


def test_illisible_faux():
    m = _module()
    frais, _ = m.frais_dans_la_fenetre(b"<rss><channel>pas ferme", maintenant=MAINTENANT, fenetre_h=24)
    assert frais is False
