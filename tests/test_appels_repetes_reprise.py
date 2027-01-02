"""Issue #728 (02/01 03:36Z) : appels-repetes tenait la seule place du worker du VPS près de 30 min.

Il relisait 7 jours de générations Langfuse à chaque passage de 30 min et dépassait parfois sa limite de 900 s ; la
relance repartait de zéro. Rouge sur main : le 2e passage redemande 7 jours, et un passage coupé ne garde rien.
"""
import calendar
import json
import os
import time
import urllib.error
import urllib.parse

import pytest

JOUR = 86400
DEPART = 1_798_861_000
FORMAT = "%Y-%m-%dT%H:%M:%SZ"


class FauxLangfuse:
    """Rend les générations de la période demandée et note le début de chaque période."""

    def __init__(self):
        self.debuts, self.demandes, self.panne_apres = [], [], None

    def lire(self, url, entetes=None, delai=30):
        if self.panne_apres is not None and len(self.demandes) >= self.panne_apres:
            raise urllib.error.HTTPError(url, 500, "panne", None, None)
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        de, a = (calendar.timegm(time.strptime(q[c][0], FORMAT)) for c in ("fromStartTime", "toStartTime"))
        self.demandes.append(de)
        data = [{"name": "juge", "providedModelName": "m", "input": "pareil",
                 "startTime": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(t))} for t in self.debuts if de <= t < a]
        return 200, {"data": data, "meta": {}}


@pytest.fixture
def banc(charger, monkeypatch, tmp_path):
    m = charger("roles/production_flux/files/appels_repetes.py")
    serveur, horloge = FauxLangfuse(), [DEPART]
    serveur.debuts = [DEPART - 3600 - i * 21600 for i in range(40)]  # 10 jours, une toutes les 6 h
    (tmp_path / "porte.jsonl").write_text("")
    monkeypatch.setattr(m, "SORTIE", str(tmp_path / "appels_repetes"))
    monkeypatch.setattr(m, "PORTE", str(tmp_path / "porte.jsonl"))
    monkeypatch.setattr(m, "POINTEUR", str(tmp_path / "absent"))
    monkeypatch.setattr(m, "lire_json", serveur.lire)
    monkeypatch.setattr(m, "cles_langfuse", lambda *a: ("p", "s"))
    monkeypatch.setattr(m.time, "time", lambda: horloge[0])

    def passage(avance=0):
        horloge[0] += avance
        serveur.demandes = []
        code, res = m.executer()
        return code, sum(g["n"] for g in res["langfuse"])

    return passage, serveur, horloge, tmp_path / "appels_repetes_generations.json"


def test_le_deuxieme_passage_ne_relit_que_le_recent(banc):
    passage, serveur, horloge, _ = banc
    assert passage() == (0, 28)
    # Une génération neuve, et une commencée il y a 3 h mais reçue seulement maintenant.
    serveur.debuts += [DEPART + 1740, DEPART - 9000]
    assert passage(1800) == (0, 30)
    assert min(serveur.demandes) >= horloge[0] - JOUR


def test_un_passage_coupe_reprend_ou_il_en_etait(banc):
    passage, serveur, horloge, _ = banc
    serveur.panne_apres = 3
    assert passage()[0] == 1
    serveur.panne_apres = None
    assert passage(1800) == (0, 28)
    assert min(serveur.demandes) >= horloge[0] - 5 * JOUR


def test_les_generations_de_plus_de_7_jours_sortent(banc):
    passage, _, _, _ = banc
    assert passage() == (0, 28)
    assert passage(8 * JOUR) == (0, 0)


def test_cache_illisible_tout_est_relu(banc):
    passage, serveur, horloge, cache = banc
    cache.write_text("{")
    assert passage() == (0, 28)
    assert min(serveur.demandes) == horloge[0] - 7 * JOUR
    assert len(json.loads(cache.read_text())["generations"]) == 28
    assert os.stat(cache).st_mode & 0o077 == 0
