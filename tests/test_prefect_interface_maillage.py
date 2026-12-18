"""Ocyan 18/12 19:02Z : « Je veux voir en live l'activité ». Depuis son portable (maillage), http://100.64.0.2:4200 charge
l'interface de Prefect mais affiche « Unable to connect to Prefect server » : le serveur démarre avec --host 127.0.0.1,
donc l'interface dit au navigateur d'appeler http://127.0.0.1:4200/api, c'est-à-dire le portable lui-même.
Réglage officiel de Prefect 3 (src/prefect/settings/models/server/ui.py) : PREFECT_SERVER_UI_API_URL, l'adresse de l'API
vue par le navigateur, ici celle de la tour sur le maillage (relayée par tailscale serve, rôle maillage_serve)."""
import os

import jinja2
import yaml

from conftest import RACINE


def _rendre():
    with open(os.path.join(RACINE, "roles/prefect_serveur/defaults/main.yml"), encoding="utf-8") as f:
        defauts = yaml.safe_load(f)
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(os.path.join(RACINE, "roles/prefect_serveur/templates")),
                             undefined=jinja2.StrictUndefined)
    v = dict(defauts, prefect_serveur_binaire="/home/godadmin/.local/bin/prefect")
    v["prefect_serveur_ui_api_url"] = env.from_string(v["prefect_serveur_ui_api_url"]).render(v)
    return env.get_template("prefect-server.service.j2").render(v)


def test_interface_appelle_l_api_par_le_maillage():
    texte = _rendre()
    assert "Environment=PREFECT_SERVER_UI_API_URL=http://100.64.0.2:4200/api" in texte


def test_ecoute_reste_locale():
    # tailscale serve relaie 100.64.0.2:4200 vers 127.0.0.1:4200 ; le serveur n'écoute jamais ailleurs.
    assert "--host 127.0.0.1 --port 4200" in _rendre()


def test_port_relaye_sur_le_maillage():
    with open(os.path.join(RACINE, "roles/maillage_serve/defaults/main.yml"), encoding="utf-8") as f:
        ports = yaml.safe_load(f)["maillage_serve_ports"]["tour"]
    assert {"nom": "prefect", "port": 4200} in ports
