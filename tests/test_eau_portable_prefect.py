"""Eau, le portable prend sa part (coordination 18/12 16:03Z ; Ocyan « Mon portable a le meilleure cpu et il est branché »,
« utiliser le CPU de ma tour et de mon PC portable ») : le portable Windows a un worker Prefect officiel dans le pool
« eau » (file portable + file commune, limite 2), seulement sur le secteur, qui parle au serveur de la tour par le
maillage (tailscale serve, déjà posé : 100.64.0.2:4200). Et le code d'étape tourne sous Windows (pas d'os.uname)."""
import json
import os

import yaml

from conftest import RACINE
from test_eau_placement import _flux


def _yaml(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_etape_tourne_sans_os_uname(charger, monkeypatch):
    f = _flux(charger)
    monkeypatch.delattr(f.os, "uname", raising=False)
    r = f.etape("presence")
    assert json.loads(r["message"])["machine"]


def _taches():
    return _yaml("roles/portable_windows/tasks/prefect.yml")


def test_worker_prefect_du_portable_sur_secteur_seulement():
    t = [x for x in _taches() if "community.windows.win_scheduled_task" in x][0]["community.windows.win_scheduled_task"]
    assert t["name"] == "EmpireIA-Prefect"
    import jinja2
    args = jinja2.Template(t["actions"][0]["arguments"]).render(**_yaml("roles/portable_windows/defaults/main.yml"))
    for morceau in ("worker start", "--pool eau", "--work-queue portable", "--work-queue commun",
                    "--name portable-1", "--type process", "--limit 2"):
        assert morceau in args, morceau
    assert t["disallow_start_if_on_batteries"] is True and t["stop_if_going_on_batteries"] is True


def test_portable_parle_au_serveur_de_la_tour_par_le_maillage():
    d = _yaml("roles/portable_windows/defaults/main.yml")
    assert d["prefect_portable_api_url"] == "http://100.64.0.2:4200/api"
    servis = _yaml("roles/maillage_serve/defaults/main.yml")["maillage_serve_ports"]["tour"]
    assert {"nom": "prefect", "port": 4200} in servis
    assert d["prefect_version_portable"] == _yaml("roles/prefect_worker/defaults/main.yml")["prefect_version"]
    main = _yaml("roles/portable_windows/tasks/main.yml")
    assert any(x.get("ansible.builtin.import_tasks") == "prefect.yml" for x in main)


def test_canari_et_etape_deployes_sur_la_file_portable():
    texte = open(os.path.join(RACINE, "roles/portable_windows/tasks/prefect.yml"), encoding="utf-8").read()
    assert "canari_prefect.py" in texte and "deployer_flux.py" in texte
    deploie = [x for x in _taches() if "deploy" in x.get("name", "").lower() or "Déploiement" in x.get("name", "")]
    assert any("portable" in str(x) for x in deploie)


def test_gatus_voit_la_file_du_portable():
    with open(os.path.join(RACINE, "roles/gatus_preuves/templates/50-lot9b.yaml.j2"), encoding="utf-8") as f:
        assert "/api/work_pools/eau/queues/portable" in f.read()
