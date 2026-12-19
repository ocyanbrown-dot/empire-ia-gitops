"""Lot 1 des sondes réelles (coordination 19/12 08:59Z, règle [F-25] : « une sonde réelle par module, officielle Gatus,
pas de faux vert »). 138 modules nommaient une sonde Gatus jamais posée, donc restaient DÉCIDÉ (preuve installe
ILLISIBLE). Le tri du 19/12 a trouvé 8 modules qu'une sonde Gatus peut vraiment mesurer sans code maison ; les 130
autres n'ont pas de surface réseau, ne sont pas déployés ou sont des pièces maison, et attendent leur mesure officielle.

Rouge sur main : 56-modules.yaml n'existe pas, aucune des 8 sondes nommées dans les fiches n'est posée."""
import json
import os

import yaml

from conftest import RACINE

SONDES = {
    3: "honcho",
    21: "tunnel-prefect-vps",
    39: "wireguard-secours",
    115: "nomad-services",
    158: "canari-conftest",
    344: "molecule-barriere",
    345: "ansible-lint-barriere",
    347: "barriere-lychee",
}


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def _conf():
    import jinja2
    d = yaml.safe_load(lire("roles/gatus_preuves/defaults/main.yml"))
    texte = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(
        lire("roles/gatus_preuves/templates/56-modules.yaml.j2")).render(**d)
    return d, yaml.safe_load(texte)


def test_les_8_sondes_sont_posees_et_nommees_dans_leur_fiche():
    d, conf = _conf()
    assert "56-modules.yaml" in d["gatus_fichiers_geres"]
    sondes = {e["name"]: e for e in conf["endpoints"]}
    fiches = {f["numero"]: f for f in json.loads(lire("docs/SLO_MODULES.json"))["modules"]}
    for numero, nom in SONDES.items():
        assert nom in sondes, nom
        assert nom in json.dumps(fiches[numero]["preuve"]), (numero, nom)
    taches = lire("roles/gatus_preuves/tasks/main.yml")
    assert "56-modules.yaml.j2" in taches and "conf_gatus_modules.changed" in taches
    assert "services/gatus/conf.d/56-modules.yaml" in taches


def test_aucun_faux_vert():
    """Chaque sonde HTTP lit le travail quand le service en montre (corps), jamais un statut seul sauf Honcho, dont
    /health ne prouve que RÉPOND ; aucun secret dans une adresse."""
    _, conf = _conf()
    sondes = {e["name"]: e for e in conf["endpoints"]}
    for nom, e in sondes.items():
        assert "token" not in e["url"].lower() and "@" not in e["url"], nom
        if e["url"].startswith("tcp://"):
            assert e["conditions"] == ["[CONNECTED] == true"], nom
        elif nom != "honcho":
            assert any(c.startswith("[BODY]") for c in e["conditions"]), nom
    assert "[BODY] == true" in sondes["tunnel-prefect-vps"]["conditions"]
    for nom in ("canari-conftest", "molecule-barriere", "ansible-lint-barriere", "barriere-lychee"):
        e = sondes[nom]
        assert "status=completed" in e["url"] and "branch=main" in e["url"], nom
        assert "[BODY].workflow_runs[0].conclusion == success" in e["conditions"], nom
        # API GitHub sans jeton : 60 appels par heure ; 4 sondes toutes les 15 min = 16 par heure.
        assert e["interval"] == "15m", nom
    services = sondes["nomad-services"]["conditions"]
    assert sum("ServiceName" in c for c in services) >= 3
