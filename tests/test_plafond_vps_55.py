"""[F-18] [R-12] Ocyan 19/12 16:37Z : « okay donc on monte la limite permise a 55% pour le vps ». Hostinger vide les
crédits CPU du VPS au-dessus de 60 % de ses 2 cœurs : 55 % reste sous ce seuil. Tour et portable restent à 85 %.
Une seule source (roles/eau/defaults/main.yml, [F-26]) et chaque endroit qui recopie le chiffre (règles de Prometheus,
objectif de Sloth, sonde Gatus, eau_mesure.py) dit 55. Rouge sur main : tout dit 30."""
import os
import re

import yaml

from conftest import RACINE


def _lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def test_source_unique_a_55():
    d = yaml.safe_load(_lire("roles/eau/defaults/main.yml"))
    assert d["eau_plafonds_pct"] == {"vps": 55, "tour": 85, "portable": 85, "portables_ubuntu": 90}


def test_mots_d_ocyan_dans_focus_et_rappels():
    for doc in ("docs/FOCUS.md", "docs/RAPPELS.md"):
        t = _lire(doc).replace("\n  ", " ").replace("\n   ", " ")
        assert "on monte la limite permise a 55% pour le vps" in t, doc


def test_prometheus_sloth_gatus_et_mesure_a_55():
    regles = _lire("roles/verite/templates/regles_verite.yml.j2")
    assert 'expr: vector(55)\n        labels: {machine: vps, plafond: "55"}' in regles
    assert "EauVpsVaDepasser55" in regles and "> 55" in regles.split("EauVpsVaDepasser55", 1)[1].split("- alert:", 1)[0]
    slo = _lire("slo/eau.yaml")
    assert "eau-vps-sous-55" in slo and "> bool 55" in slo and "sous-30" not in slo
    gatus = yaml.safe_load(_lire("roles/verite/defaults/main.yml"))
    sondes = [s for v in gatus.values() if isinstance(v, list) for s in v if isinstance(s, dict) and str(s.get("nom", "")).startswith("VPS sous")]
    assert sondes and all(s["seuil"] == 55 for s in sondes)
    assert re.search(r'PLAFONDS_PCT = \{"vps": 55, "tour": 85, "portable": 85\}', _lire("roles/eau/files/eau_mesure.py"))


def test_plus_aucun_identifiant_a_30_hors_historique():
    for chemin in ("slo/eau.yaml", "roles/verite/templates/regles_verite.yml.j2", "roles/verite/defaults/main.yml",
                   "docs/SLO_MODULES.json", "outils/tests_prometheus/sloth_eau.yml"):
        t = _lire(chemin)
        for ancien in ("eau-vps-sous-30", "EauVpsSous30", "EauVpsVaDepasser30", "vps-sous-30"):
            assert ancien not in t, (chemin, ancien)
