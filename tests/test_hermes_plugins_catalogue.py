"""Ocyan 19/12 07:49Z (plugins officiels de Hermes) et 16:01Z (« check tt ça ») : les plugins actifs de Hermes sont
déclarés au dépôt avec leur origine, catalogue officiel de Hermes (palier official ou verified) ou pièce maison citée par
son issue ; Conftest refuse tout autre plugin et le rôle compare la liste au config.yaml vivant.
Rouge sur main : la liste, la politique et la comparaison n'existent pas."""
import os
import re

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def defauts():
    return yaml.safe_load(lire("roles", "hermes_config", "defaults", "main.yml"))


def test_plugins_vivants_declares_avec_leur_origine():
    d = defauts()
    noms = {p["nom"]: p for p in d["hermes_plugins_actifs"]}
    # plugins.enabled de ~/.hermes/config.yaml lu sur le VPS le 19/12 à 11:30 ET
    assert set(noms) == {"empire-garde-sortie", "empire-glm", "google", "hermes-mobile-app-connector", "langfuse",
                         "qqbot", "weixin"}
    for n in ("google", "hermes-mobile-app-connector", "langfuse", "qqbot", "weixin"):
        assert noms[n]["origine"] == "catalog:official", n
    for n in ("empire-garde-sortie", "empire-glm"):
        assert noms[n]["origine"] == "maison" and re.fullmatch(r"#\d+", noms[n]["issue"]), n
    assert d["hermes_plugins_paliers_admis"] == ["official", "verified"]


def test_politique_conftest_et_temoin():
    r = lire("policy", "hermes_plugins", "hermes_plugins.rego")
    assert "hermes_plugins_actifs" in r and '"maison"' in r and "catalog:" in r
    v = lire("ci", "verifs.sh")
    assert "--policy policy/hermes_plugins roles/hermes_config/defaults/main.yml" in v
    assert 'catalog:community' in v  # témoin fautif qui doit être refusé


def test_derive_lue_sans_rien_ecrire():
    taches = yaml.safe_load(lire("roles", "hermes_config", "tasks", "main.yml"))
    t = [x for x in taches if x["name"].startswith("Plugins actifs de Hermes = ceux déclarés au dépôt")]
    assert t and "ansible.builtin.assert" in t[0]
    assert "hermes_plugins_actifs" in t[0]["ansible.builtin.assert"]["that"][0]
