"""30/12 23:52Z, VPS : netdata.service relancée à côté du conteneur Nomad en marche depuis 5 h (alerte ServiceHorsNomad).
Le rôle lit le job netdata sur l'API Nomad ; lecture ratée = attente du conteneur sautée = statut 0, pris pour « le job
ne sert pas ici ». Une lecture ratée ne dit rien du job : l'unité ne doit pas bouger.
Rouge sur main : l'unité reprend quand l'API n'a pas répondu."""
import os

import jinja2
import yaml
from conftest import RACINE

TACHES = yaml.safe_load(open(os.path.join(RACINE, "roles", "netdata", "tasks", "main.yml"), encoding="utf-8"))


def _tache(debut):
    return next(t for t in TACHES if t["name"].startswith(debut))


def _joue(tache, **v):
    env = jinja2.Environment()
    env.filters["bool"] = bool
    v = dict({"ansible_check_mode": False, "nd_enfant": True}, **v)
    return all(env.compile_expression(str(c))(**v) for c in tache["when"])


REPREND = _tache("Le job netdata ne sert pas ici")
ARRET = _tache("Unité netdata désactivée et arrêtée")
SAUTEE = {"skipped": True}


def test_api_nomad_illisible_l_unite_ne_bouge_pas():
    for lecture in ({"status": -1}, {"status": 500}, {}):
        assert not _joue(REPREND, nd_job=lecture, nd_job_sert=SAUTEE), lecture
        assert not _joue(ARRET, nd_job=lecture, nd_job_sert=SAUTEE), lecture


def test_l_unite_reprend_si_le_job_manque_ou_ne_sert_pas():
    assert _joue(REPREND, nd_job={"status": 404}, nd_job_sert=SAUTEE)
    assert _joue(REPREND, nd_job={"status": 200}, nd_job_sert={"status": -1})


def test_l_unite_s_arrete_si_le_job_sert():
    assert _joue(ARRET, nd_job={"status": 200}, nd_job_sert={"status": 200})
    assert not _joue(REPREND, nd_job={"status": 200}, nd_job_sert={"status": 200})


def test_la_lecture_du_job_est_reessayee():
    lecture = _tache("Job Nomad netdata lu sur le serveur")
    assert lecture.get("retries", 0) >= 3 and "404" in str(lecture.get("until", ""))
