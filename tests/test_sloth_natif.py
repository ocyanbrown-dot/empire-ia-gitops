"""Sloth au format natif (oui d'Ocyan 18/12 18:13Z : « toutes les options et toutes les fonctionnalités d'un module
doivent toutes être activées »). OpenSLO v1alpha ne porte pas l'alerte de Sloth : les alertes page et ticket
(multi-fenêtres, multi-vitesses, slok/sloth) dormaient et deux alertes écrites à la main les remplaçaient.

Rouge sur main : slo/*.yaml en OpenSLO, sans alerting, et SloBudgetBruleVite écrite à la main.
Vert : chaque objectif est en prometheus/v1 avec page_alert et ticket_alert actives, OpenSLO (fiche 355) est
remplacé, et une alerte page est possible (seuil 14,4 fois le budget sous 1)."""
import glob
import json
import os
import shutil
import subprocess

import pytest
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def objectifs():
    return {os.path.basename(f)[:-5]: yaml.safe_load(open(f, encoding="utf-8"))
            for f in sorted(glob.glob(os.path.join(RACINE, "slo", "*.yaml")))}


def test_format_natif_avec_alertes_page_et_ticket():
    objs = objectifs()
    assert objs
    for nom, d in objs.items():
        assert d.get("version") == "prometheus/v1", nom
        assert d.get("service") == nom, nom
        assert d.get("slos"), nom
        for s in d["slos"]:
            a = s.get("alerting") or {}
            assert str(a.get("name", "")).startswith("SloBudget"), (nom, s.get("name"))
            for genre in ("page_alert", "ticket_alert"):
                assert genre in a and not (a[genre] or {}).get("disable"), (nom, genre)
            # 14,4 fois le budget doit rester sous 1, sinon l'alerte page ne peut jamais partir (elle dormirait).
            assert 14.4 * (1 - s["objective"] / 100) < 1, (nom, s["objective"])


def test_openslo_remplace_par_le_format_natif():
    defauts = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    assert "openslo" not in defauts["verite_slo"]
    assert sorted(defauts["verite_slo"]) == sorted(objectifs())
    fiches = json.loads(lire("docs/SLO_MODULES.json"))["modules"]
    m355 = [m for m in fiches if m["numero"] == 355][0]
    assert "openslo" not in m355["module"].lower() and m355["depot"] == "slok/sloth"
    sondes = {m.get("sonde_slo") for m in fiches}
    for nom in objectifs():
        assert "slo-" + nom in sondes, nom


def test_plus_d_alerte_de_brulure_ecrite_a_la_main():
    regles = lire("roles/verite/templates/regles_verite.yml.j2")
    assert "alert: SloBudgetBruleVite" not in regles and "alert: SloBudgetGlisse" not in regles


@pytest.mark.skipif(not (os.environ.get("SLOTH_BIN") or shutil.which("sloth")), reason="binaire sloth absent")
def test_sloth_valide_et_genere_les_alertes(tmp_path):
    sloth = os.environ.get("SLOTH_BIN") or shutil.which("sloth")
    subprocess.run([sloth, "validate", "--no-log", "-i", os.path.join(RACINE, "slo"), "-n", r"\.yaml$"], check=True)
    subprocess.run([sloth, "generate", "--no-log", "-i", os.path.join(RACINE, "slo"), "-n", r"\.yaml$",
                    "-o", str(tmp_path)], check=True)
    alertes = set()
    for f in tmp_path.rglob("*.yaml"):
        for g in (yaml.safe_load(open(f)) or {}).get("groups", []):
            alertes |= {(r["alert"], r["labels"]["sloth_severity"]) for r in g["rules"] if "alert" in r}
    assert {s for _, s in alertes} == {"page", "ticket"}
