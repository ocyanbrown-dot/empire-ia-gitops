"""351 CrowdSec — le canari horaire prouve le TRAVAIL de bout en bout : une VRAIE décision de ban CrowdSec devient un
VRAI blocage nftables en moins de 60 s. Ce test vérifie la LOGIQUE métier du canari (roles/crowdsec/templates/
empire-crowdsec-canari.py.j2) rendue avec des variables de test, SANS cscli/nft/LAPI réels — donc sans effet de bord :

  (a) décision posée ET le videur bloque l'adresse dans le délai   -> canari VERT (ok=1, Gatus success=true) ;
  (b) décision posée mais le videur ne bloque jamais dans le délai -> canari ROUGE (ok=0, « pas bloquée ») ;
  (c) cscli/LAPI injoignable (la décision n'a pas pu être posée)   -> canari ROUGE, JAMAIS un faux vert.

Preuve rouge-vert (ci/preuve_rouge_vert.py) : sur main le gabarit n'existe pas -> _canari() lève FileNotFoundError ->
rouge ; avec ce correctif il est rendu puis importé -> vert. Rendu Jinja StrictUndefined comme
tests/test_restic_sentinelle.py ; fonctions pures importées du gabarit rendu (importlib, comme test_autosub_canari.py)."""
import importlib.util
import os

import jinja2

from conftest import RACINE

GABARIT = "roles/crowdsec/templates/empire-crowdsec-canari.py.j2"
VARS = {
    "inventory_hostname": "tour",
    "crowdsec_canari_ip": "192.0.2.10",
    "crowdsec_textfile": "/var/lib/prometheus/node-exporter/empire_crowdsec.prom",
    "crowdsec_gatus_url": "http://127.0.0.1:8090",
}


def _horloge_qui_avance(pas=10.0):
    """Fausse horloge monotone : chaque appel avance de `pas` secondes (aucune vraie attente dans le test)."""
    etat = {"t": 0.0}

    def horloge():
        etat["t"] += pas
        return etat["t"]

    return horloge


def _canari(tmp_path):
    """Rend le .py.j2 avec les variables de test, l'écrit, puis l'importe : les fonctions pures deviennent appelables.
    Le module rendu n'est pas « __main__», donc main() (cscli/nft) NE s'exécute PAS à l'import.
    Sur main le gabarit est absent -> open() lève FileNotFoundError -> le test est rouge (preuve rouge-vert)."""
    texte = open(os.path.join(RACINE, GABARIT), encoding="utf-8").read()
    rendu = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(texte).render(**VARS)
    chemin = tmp_path / "crowdsec_canari.py"
    chemin.write_text(rendu, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("crowdsec_canari_rendu", str(chemin))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_attaque_bloquee_canari_vert(tmp_path):
    # Le videur bloque l'adresse au 2e sondage nftables, bien avant le délai -> ok, et Gatus vert.
    m = _canari(tmp_path)
    sondages = {"n": 0}

    def videur_bloque():
        sondages["n"] += 1
        return sondages["n"] >= 2

    ok, secondes = m.attendre_blocage(0, videur_bloque, delai=60, dort=lambda _s: None,
                                      horloge=_horloge_qui_avance())
    assert ok is True
    assert secondes >= 0
    assert m.params_gatus(ok, 0, "", 60) == {"success": "true", "error": ""}
    metrique = m.rendre_metrique("tour", ok, secondes, 1700000000)
    assert 'empire_crowdsec_canari_ok{machine="tour"} 1' in metrique


def test_b_jamais_bloquee_canari_rouge(tmp_path):
    # Décision posée (rc 0) mais le videur ne bloque jamais : l'attente expire -> ok faux, Gatus rouge « pas bloquée ».
    m = _canari(tmp_path)
    ok, secondes = m.attendre_blocage(0, lambda: False, delai=60, dort=lambda _s: None,
                                      horloge=_horloge_qui_avance())
    assert ok is False
    params = m.params_gatus(ok, 0, "", 60)
    assert params["success"] == "false"
    assert "n'a pas ete bloquee" in params["error"]
    assert 'empire_crowdsec_canari_ok{machine="tour"} 0' in m.rendre_metrique("tour", ok, secondes, 1700000000)


def test_c_lapi_injoignable_canari_rouge_pas_de_faux_vert(tmp_path):
    # cscli/LAPI en échec (rc != 0) : aucune décision posée -> aucune attente, ok faux, et Gatus rouge avec la cause.
    m = _canari(tmp_path)
    videur = {"appele": False}

    def videur_bloque():
        videur["appele"] = True  # ne doit jamais être sondé si la décision n'a pas pu être posée
        return True

    ok, _ = m.attendre_blocage(1, videur_bloque, delai=60, dort=lambda _s: None,
                               horloge=_horloge_qui_avance())
    assert ok is False
    assert videur["appele"] is False
    params = m.params_gatus(ok, 1, "connection refused", 60)
    assert params["success"] == "false"
    assert "cscli decisions add a echoue" in params["error"]


def test_metrique_format_node_exporter(tmp_path):
    # Le textfile porte les 3 séries attendues par node_exporter, étiquetées par machine.
    m = _canari(tmp_path)
    metrique = m.rendre_metrique("tour", True, 12.3, 1700000000)
    assert 'empire_crowdsec_canari_ok{machine="tour"} 1' in metrique
    assert 'empire_crowdsec_canari_secondes{machine="tour"} 12.3' in metrique
    assert 'empire_crowdsec_canari_horodatage{machine="tour"} 1700000000' in metrique
