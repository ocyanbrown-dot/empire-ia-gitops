"""19/12 19:09Z (Prometheus) : 37 Headscale RÉPOND, 38 Tailscale DÉCIDÉ (preuve INSTALLÉ illisible : la sonde Gatus
maillage-tailscale n'existe pas, son fichier etat/maillage.txt serait une pièce maison). Le travail du maillage est
mesuré de l'extérieur par blackbox_exporter (module icmp, job icmp_maillage de Prometheus de la tour) : la tour joint
le VPS (100.64.0.1) et le portable (100.64.0.3) par leur adresse du maillage. Objectif de Sloth maillage-joignable :
travail de 37 (Headscale coordonne les clés) et de 38 (chaque client joint les autres) ; preuves de 38 sur cette mesure,
deux copies (VPS et portable)."""
import json
import os

import yaml

from conftest import RACINE


def fiche(n):
    d = json.load(open(os.path.join(RACINE, "docs", "SLO_MODULES.json"), encoding="utf-8"))
    L = d if isinstance(d, list) else d.get("modules")
    L = L if isinstance(L, list) else list(L.values())
    return [m for m in L if str(m.get("numero")) == str(n)][0]


def test_objectif_sloth_du_maillage():
    s = yaml.safe_load(open(os.path.join(RACINE, "slo", "maillage.yaml"), encoding="utf-8"))
    assert s["service"] == "maillage"
    slo = s["slos"][0]
    assert slo["name"] == "maillage-joignable"
    assert 'job="icmp_maillage"' in slo["sli"]["events"]["total_query"]
    assert "=~" not in json.dumps(s)


def test_travail_de_37_et_38_sur_l_objectif():
    for n in (37, 38):
        assert fiche(n)["preuve"]["travail"] == {"sloth": [["maillage", "maillage-joignable"]]}, n


def test_preuves_de_38_lues_dans_prometheus():
    p = fiche(38)["preuve"]
    for niveau in ("installe", "demarre", "repond"):
        assert 'job="icmp_maillage"' in p[niveau]["promql"], niveau
        assert "gatus" not in p[niveau]["promql"]
    assert p.get("copies") == 2
    assert "maillage.txt" not in fiche(38)["sli_requete"]
