"""Alerte SondeGatusRouge reel-appels-repetes, 24/12 : ClickHouse (plafond 1,32 GiB) tue la lecture d'une page de 1 000
générations, Langfuse répond 422 « narrow your request ». Le lecteur doit reprendre la même page en plus petit, sans
perdre ni doubler une génération, et dire l'échec si la plus petite page est refusée aussi. Rouge sur main."""
import importlib.util
import pathlib
import urllib.error
import urllib.parse

import pytest

RACINE = pathlib.Path(__file__).resolve().parent.parent


FLUX = ["roles/production_flux/files/appels_repetes.py", "roles/prefect_worker/files/bertopic_groupes.py"]


def charger(chemin):
    spec = importlib.util.spec_from_file_location(pathlib.Path(chemin).stem + "_422", RACINE / chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def faux_langfuse(total, limite_acceptee, vus):
    def lire(url, entetes=None, delai=30):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        limite, debut = int(q["limit"]), int(q.get("cursor", 0))
        vus.append(limite)
        if limite > limite_acceptee:
            raise urllib.error.HTTPError(url, 422, "Unprocessable", {}, None)
        fin = min(total, debut + limite)
        return 200, {"data": [{"id": i} for i in range(debut, fin)],
                     "meta": {"cursor": str(fin)} if fin < total else {}}
    return lire


def lire_tout(m, tmp_path, total, limite_acceptee, vus):
    faux = faux_langfuse(total, limite_acceptee, vus)
    if m.__name__.startswith("bertopic"):
        env = {"LANGFUSE_PUBLIC_KEY": "a", "LANGFUSE_SECRET_KEY": "b"}
        return m.generations("d", "f", env, faux, "http://lf")
    cles = tmp_path / "cles.env"
    cles.write_text("LANGFUSE_PUBLIC_KEY=a\nLANGFUSE_SECRET_KEY=b\n", encoding="utf-8")
    return m.generations("d", "f", "core", faux, "http://lf", str(cles))


@pytest.mark.parametrize("flux", FLUX)
def test_422_reprend_la_page_en_plus_petit(tmp_path, monkeypatch, flux):
    monkeypatch.setattr("time.sleep", lambda s: None)
    vus = []
    obs, cause = lire_tout(charger(flux), tmp_path, 14300, 250, vus)
    assert cause is None
    assert [o["id"] for o in obs] == list(range(14300))
    assert vus[:3] == [1000, 500, 250]


@pytest.mark.parametrize("flux", FLUX)
def test_422_a_la_plus_petite_page_reste_un_echec(tmp_path, monkeypatch, flux):
    monkeypatch.setattr("time.sleep", lambda s: None)
    vus = []
    obs, cause = lire_tout(charger(flux), tmp_path, 300, 0, vus)
    assert obs == [] and "HTTP 422" in cause
    assert len(vus) < 15
