"""Eau, placement du travail déplaçable (coordination 18/12 16:03Z, demande d'Ocyan « utiliser le CPU de ma tour et de
mon PC portable ») : quand le VPS dépasse son plafond (25 %), une étape CPU part vers la tour ou le portable ; la charge
du portable Windows (windows_exporter, sans node_exporter) est lue dans etat/eau.json, déjà mesurée toutes les 2 min."""
import json
import sys
import time
import types


def _faux_prefect():
    p = types.ModuleType("prefect")

    def deco(*a, **k):
        if a and callable(a[0]) and not k:
            return a[0]

        def envelopper(f):
            f.cache_policy = k.get("cache_policy")
            f.name = k.get("name", f.__name__)
            return f
        return envelopper
    p.flow = p.task = deco
    cp = types.ModuleType("prefect.cache_policies")
    cp.INPUTS = object()
    st = types.ModuleType("prefect.states")
    st.Completed = st.Failed = lambda **k: k
    sys.modules.update({"prefect": p, "prefect.cache_policies": cp, "prefect.states": st})


def _flux(charger):
    _faux_prefect()
    return charger("roles/production_flux/files/flux_reel.py")


def _ress(vps, tour, portable):
    return {"vps": {"en_ligne": True, "charge_pct": vps, "plafond_pct": 25, "types": ["cpu", "saas"]},
            "tour": {"en_ligne": True, "charge_pct": tour, "types": ["cpu", "gpu"]},
            "portable": {"en_ligne": True, "charge_pct": portable, "types": ["cpu"]}}


def test_vps_au_dessus_du_plafond_cede_le_cpu(charger):
    f = _flux(charger)
    # Le VPS à 40 % (plafond 25 %) n'est pas pris même si les autres sont plus chargés en % : il passe en dernier.
    nom, raison = f.choisir("cpu", _ress(40.0, 90.0, 60.0))
    assert nom == "portable", raison


def test_vps_sous_le_plafond_reste_candidat(charger):
    f = _flux(charger)
    nom, _ = f.choisir("cpu", _ress(10.0, 90.0, 60.0))
    assert nom == "vps"


def test_vps_seul_en_ligne_garde_le_travail(charger):
    f = _flux(charger)
    r = _ress(40.0, 0.0, 0.0)
    r["tour"]["en_ligne"] = r["portable"]["en_ligne"] = False
    nom, raison = f.choisir("cpu", r)
    assert nom == "vps" and "plafond" in raison


def test_charge_du_portable_lue_dans_eau_json(charger, tmp_path):
    f = _flux(charger)
    eau = tmp_path / "eau.json"
    eau.write_text(json.dumps({"machines": {"portable": {"cpu_pct": 31.0, "coeurs": 8},
                                            "vps": {"cpu_pct": 70.0, "steal_pct": 40.0, "coeurs": 2}}}))
    assert f.charge_eau(str(eau), "portable") == (31.0, 8)
    # Le VPS est jugé sur le travail de ses services (CPU moins la part de l'hébergeur), comme eau_mesure.py.
    assert f.charge_eau(str(eau), "vps") == (30.0, 2)


def test_eau_json_trop_vieux_refuse(charger, tmp_path):
    f = _flux(charger)
    eau = tmp_path / "eau.json"
    eau.write_text(json.dumps({"machines": {"portable": {"cpu_pct": 31.0, "coeurs": 8}}}))
    vieux = time.time() - 3600
    import os
    os.utime(str(eau), (vieux, vieux))
    try:
        f.charge_eau(str(eau), "portable")
    except ValueError as e:
        assert "vieux" in str(e)
    else:
        raise AssertionError("une mesure d'une heure ne doit pas servir au placement")
