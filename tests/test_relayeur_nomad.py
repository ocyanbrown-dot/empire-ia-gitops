"""Relayeur des sessions de la tour (issue #670 ; Ocyan 20/12 2:51 AM ET « il faut que tu sois capable de relancer à
chaque fois »). Job Nomad périodique qui relance « claude -p » depuis la note de relais d'une session arrêtée.

Rouge sur main : aucun job relayeur, aucune sonde Gatus, aucune route d'alerte. Les tests de décision exécutent le
script embarqué dans le job (à toute heure, 6 relais par jour de Toronto, module terminé, aucun nouveau commit,
erreur ou limite d'usage)."""
import datetime
import os
import re
import textwrap
from zoneinfo import ZoneInfo

from conftest import RACINE

JOB = os.path.join(RACINE, "nomad/jobs/relayeur.nomad.hcl")
TZ = ZoneInfo("America/Toronto")


def _job():
    return open(JOB, encoding="utf-8").read()


def _script():
    m = re.search(r'destination = "local/relayeur.py".*?data\s*=\s*<<-EOT\n(.*?)\n\s*EOT', _job(), re.S)
    return textwrap.dedent(m.group(1))


def _module():
    ns = {"__name__": "relayeur"}
    exec(compile(_script(), "relayeur.py", "exec"), ns)
    return ns


def _t(jour, h, mn=0):
    return datetime.datetime(2026, 12, jour, h, mn, tzinfo=TZ).timestamp()


def test_job_periodique_unique_sur_la_tour():
    j = _job()
    assert 'job "relayeur"' in j and 'type        = "batch"' in j
    assert 'time_zone        = "America/Toronto"' in j and "prohibit_overlap = true" in j
    assert re.search(r'# contrainte : fichiers de la tour.*\n\s*constraint \{\n\s*attribute = "\$\{node\.unique\.name\}"\n\s*value     = "tour"', j)


def test_commande_officielle_sans_bare():
    s = _script()
    assert '"-p", invite, "--model", modele, "--permission-mode", "auto"' in s
    assert "--bare" not in s
    # Ocyan 20/12 1:49 PM ET : Sonnet par défaut, variable de job modifiable.
    assert 'os.environ.get("RELAYEUR_MODELE") or "sonnet"' in s
    assert 'variable "modele"' in _job() and 'default = "sonnet"' in _job()
    assert "RELAYEUR_MODELE          = var.modele" in _job()
    assert "50 000 jetons" in s


def test_script_sans_syntaxe_de_gabarit():
    # consul-template lit {{ }} et HCL lit ${ et %{ : le script ne doit en contenir aucun.
    for interdit in ("{{", "}}", "${", "%{"):
        assert interdit not in _script(), interdit


def test_a_toute_heure_sans_fenetre():
    # Ocyan 20/12 1:39 PM ET : la fenêtre de 18 h à 7 h est retirée, le relayeur relance à toute heure.
    r = _module()
    assert '"*/10 * * * *"' in _job()
    assert "dans_la_fenetre" not in r and "secondes_avant_fin" not in r
    a, mod, _, _ = r["decider"]({}, [("m", "/n/m.md", _t(21, 12), "x")], _t(21, 13), "s1")
    assert (a, mod) == ("relancer", "m")


def test_relance_puis_arrets():
    r = _module()
    note = ("bertopic", "/n/bertopic.md", _t(20, 22), "suite")
    a, mod, chemin, e = r["decider"]({}, [note], _t(20, 22, 15), "s1")
    assert (a, mod, chemin, e["compte"]) == ("relancer", "bertopic", "/n/bertopic.md", 1)
    # note réécrite, mais aucun nouveau commit : module bloqué
    note2 = ("bertopic", "/n/bertopic.md", _t(20, 23), "suite 2")
    a, _, raison, e2 = r["decider"](e, [note2], _t(20, 23, 15), "s1")
    assert a == "arret" and "commit" in raison
    # nouveau commit : relance
    a, _, _, e3 = r["decider"](e, [note2], _t(20, 23, 15), "s2")
    assert a == "relancer" and e3["compte"] == 2
    # module terminé : un seul avis
    fini = ("bertopic", "/n/bertopic.md", _t(20, 23, 30), "Statut : TERMINÉ\n")
    a, _, raison, e4 = r["decider"](e3, [fini], _t(20, 23, 45), "s3")
    assert (a, raison) == ("arret", "module terminé")
    assert r["decider"](e4, [fini], _t(20, 23, 55), "s4")[0] == "rien"


def test_six_relais_par_jour_puis_nouveau_jour():
    r = _module()
    e = {"jour": "2026-12-21", "compte": 6, "modules": {}}
    note = ("x", "/n/x.md", _t(21, 14), "y")
    a, _, raison, e = r["decider"](e, [note], _t(21, 14, 30), "s")
    assert a == "arret" and "6 relais" in raison
    assert r["decider"](e, [note], _t(21, 15), "s")[0] == "rien"
    a, _, _, e = r["decider"](e, [("x", "/n/x.md", _t(22, 1), "y")], _t(22, 1, 30), "s")
    assert a == "relancer" and e["compte"] == 1 and e["jour"] == "2026-12-22"


def test_erreur_ou_limite_arrete_la_nuit():
    r = _module()
    assert r["juger"](0, '{"result": "fini", "is_error": false}') == ""
    assert "limite" in r["juger"](1, '{"result": "Claude usage limit reached", "is_error": true}')
    assert "erreur" in r["juger"](1, "pas du json")
    assert r["decider"]({"jour": "2026-12-20", "compte": 1, "arret": "erreur", "modules": {}},
                        [("x", "/n/x.md", _t(20, 22), "y")], _t(20, 22, 30), "s")[0] == "rien"


def test_avis_ntfy_par_alertmanager_et_route_sans_hermes():
    s = _script()
    assert "http://127.0.0.1:9093/api/v2/alerts" in s and 'alertname="RelaisSession"' in s
    am = open(os.path.join(RACINE, "roles/verite/templates/alertmanager.yml.j2"), encoding="utf-8").read()
    i = am.index("alertname=\"RelaisSession\"")
    assert i < am.index("receiver: hermes\n      continue: true")


def test_sonde_gatus():
    g = open(os.path.join(RACINE, "roles/gatus_preuves/templates/56-modules.yaml.j2"), encoding="utf-8").read()
    assert "name: relayeur" in g and "/v1/var/nomad/jobs/relayeur/etat" in g and "[BODY].Items.ok == true" in g
