"""#349 Amazon Associates : le job génère un lien d'affiliation taggé valide et refuse les raccourcisseurs.

F-16 : tout script livré a son test rouge->vert. Le code de génération/validation du lien vit en ligne dans
nomad/jobs/amazon-associates.nomad.hcl (heredoc AAPY) ; ce test l'extrait et joue son --selftest (logique pure, sans
réseau ni OpenBao), puis vérifie le câblage SLO/charte (slo, verite_slo, fiche 349) pour que le module soit mesurable.
"""
import json
import os
import re
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB = os.path.join(RACINE, "nomad/jobs/amazon-associates.nomad.hcl")


def _code_inline():
    with open(JOB, encoding="utf-8") as f:
        hcl = f.read()
    m = re.search(r"(?s)<<AAPY\n(.*?)\nAAPY", hcl)
    assert m, "bloc python AAPY introuvable dans le job"
    return m.group(1)


def test_selftest_logique_lien(tmp_path):
    src = tmp_path / "amazon_associates.py"
    src.write_text(_code_inline(), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(src), "--selftest"],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "SELFTEST OK" in r.stdout, r.stdout


def test_lien_tagge_et_refus_raccourcisseur(tmp_path):
    """Charge le module extrait et vérifie directement l'attribution (tag) et le refus des redirections."""
    src = tmp_path / "amazon_associates.py"
    src.write_text(_code_inline(), encoding="utf-8")
    sys.path.insert(0, str(tmp_path))
    try:
        import amazon_associates as aa
    finally:
        sys.path.pop(0)
    lien = aa.lien_tagge("B0CANARI01", "grace-20")
    assert aa.valider_lien(lien, "grace-20")
    assert lien.endswith("tag=grace-20") and "amazon.com/dp/B0CANARI01" in lien
    # un raccourcisseur perd l'attribution : refusé
    for mauvais in ("https://amzn.to/abc123", "https://a.co/d/abcd"):
        try:
            aa.lien_tagge(mauvais, "grace-20")
            assert False, "raccourcisseur accepté: %s" % mauvais
        except ValueError:
            pass
    # tracking_id mal formé refusé
    try:
        aa.lien_tagge("B0CANARI01", "sans-suffixe")
        assert False, "tracking_id invalide accepté"
    except ValueError:
        pass


def test_slo_amazon_associates():
    p = os.path.join(RACINE, "slo/amazon-associates.yaml")
    assert os.path.isfile(p), "slo/amazon-associates.yaml absent"
    t = open(p, encoding="utf-8").read()
    assert 'service: amazon-associates' in t
    assert 'lien-affiliation-tagge' in t
    assert 'parent_id="amazon-associates"' in t


def test_verite_slo_contient():
    t = open(os.path.join(RACINE, "roles/verite/defaults/main.yml"), encoding="utf-8").read()
    i = t.find("verite_slo:")
    assert i >= 0 and "amazon-associates" in t[i:i + 4000], "amazon-associates absent de verite_slo"


def test_fiche_349():
    mods = json.load(open(os.path.join(RACINE, "docs/SLO_MODULES.json"), encoding="utf-8"))["modules"]
    f = next((m for m in mods if m.get("numero") == 349), None)
    assert f, "fiche 349 absente"
    assert f["decision"] == "décidé" and f["type"] == "cadencé"
    sloth = f["preuve"]["travail"].get("sloth")
    assert sloth == [["amazon-associates", "lien-affiliation-tagge"]], sloth
    # preuve de travail, jamais une preuve « réponse seule »
    assert "a_poser" not in f["preuve"]["travail"]
