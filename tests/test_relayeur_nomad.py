"""Relayeur des sessions de la tour (issue #670 ; Ocyan 20/12 2:51 AM ET « il faut que tu sois capable de relancer à
chaque fois »). Job Nomad périodique qui relance « claude -p » depuis la note de relais d'une session arrêtée.

Rouge sur main : aucun job relayeur, aucune sonde Gatus, aucune route d'alerte. Les tests de décision exécutent le
script embarqué dans le job (à toute heure, 6 relais par jour de Toronto, module terminé, deux relais sans commit du module,
30 tours par session, erreur ou limite d'usage)."""
import datetime
import os
import re
import subprocess
import textwrap
from zoneinfo import ZoneInfo

import pytest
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


def _aucun(module):
    return 0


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
    assert '"--max-turns", str(MAX_TOURS), "--disallowedTools", "Agent,Workflow"' in s and "MAX_TOURS = 30 " in s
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
    a, mod, _, _ = r["decider"]({}, [("m", "/n/m.md", _t(21, 12), "x")], _t(21, 13), _aucun)
    assert (a, mod) == ("relancer", "m")


def test_relance_puis_arrets():
    r = _module()
    note = ("bertopic", "/n/bertopic.md", _t(20, 22), "suite")
    a, mod, chemin, e = r["decider"]({}, [note], _t(20, 22, 15), _aucun)
    assert (a, mod, chemin, e["compte"]) == ("relancer", "bertopic", "/n/bertopic.md", 1)
    # même note : rien ; note réécrite : relance
    assert r["decider"](e, [note], _t(20, 22, 45), _aucun)[0] == "rien"
    note2 = ("bertopic", "/n/bertopic.md", _t(20, 23), "suite 2")
    a, _, _, e3 = r["decider"](e, [note2], _t(20, 23, 15), _aucun)
    assert a == "relancer" and e3["compte"] == 2
    # module terminé : un seul avis
    fini = ("bertopic", "/n/bertopic.md", _t(20, 23, 30), "Statut : TERMINÉ\n")
    a, _, raison, e4 = r["decider"](e3, [fini], _t(20, 23, 45), _aucun)
    assert (a, raison) == ("arret", "module terminé")
    assert r["decider"](e4, [fini], _t(20, 23, 55), _aucun)[0] == "rien"


def _nuits(r, avance, coupe, debut, passages, e=None, reecrit=True):
    """Joue le job toutes les 30 min avec une session qui réécrit sa note à chaque relais. Rend (relais, état, note)."""
    relais, e, mtime = 0, e or {}, debut - 1200
    lances = []
    for i in range(passages):
        t = debut + i * 1800
        a, _, _, e = r["decider"](e, [("m", "/n/m.md", mtime, "suite")], t, lambda m: max(lances) + 60 if avance and lances else 0)
        if a == "relancer":
            relais += 1
            lances.append(t)
            e["modules"]["m"]["coupe"] = coupe
            if reecrit:
                mtime = t + 300
    return relais, e, mtime


def test_module_bloque_apres_deux_relais_sans_commit_meme_apres_minuit():
    r = _module()
    for coupe, reecrit in ((False, True), (True, True), (True, False)):
        relais, e, mtime = _nuits(r, False, coupe, _t(20, 18), 96, reecrit=reecrit)   # 48 h, donc deux minuits
        assert relais == 2, (coupe, reecrit)
        assert "2 relais de suite sans nouveau commit" in e["modules"]["m"]["bloque"]
    # quelqu'un change la note : le module repart, avec deux nouveaux essais
    a, _, _, e = r["decider"](e, [("m", "/n/m.md", _t(22, 19), "consigne corrigée")], _t(22, 20), _aucun)
    assert a == "relancer" and "bloque" not in e["modules"]["m"] and e["modules"]["m"]["sans_commit"] == 0


def test_module_qui_avance_reste_borne_a_six_relais_par_jour():
    r = _module()
    relais, e, _ = _nuits(r, True, True, _t(21, 1), 40)
    assert relais == 6 and "6 relais" in e["arret"]


def _git(depot, *args):
    subprocess.run(["git", "-C", str(depot), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


def test_seul_un_commit_du_module_compte(tmp_path, monkeypatch):
    depot = tmp_path / "empire-ia-gitops"
    depot.mkdir()
    monkeypatch.setenv("HOME", str(tmp_path))
    r = _module()
    _git(depot, "init", "-q", "-b", "main")
    _git(depot, "commit", "-q", "--allow-empty", "-m", "autre travail sur honcho")
    _git(depot, "checkout", "-q", "-b", "claude/langfuse")
    _git(depot, "commit", "-q", "--allow-empty", "-m", "langfuse\n\nRelais: langfuse\n\nCo-Authored-By: x <x@x>")
    _git(depot, "checkout", "-q", "main")
    assert r["dernier_commit"]("langfuse") > 0
    # commit d'une autre session, nom dans le texte, nom plus long : rien ne compte
    assert r["dernier_commit"]("honcho") == 0
    assert r["dernier_commit"]("lang") == 0
    # dépôt illisible : aucun progrès prouvé, donc le module s'arrête
    monkeypatch.setenv("HOME", str(tmp_path / "vide"))
    assert r["dernier_commit"]("langfuse") == 0


# Sortie réelle de Claude Code 2.1.354 au plafond (21/12, --max-turns 3, serveur d'essai local), champs utiles.
PLAFOND = ('{"type": "result", "subtype": "error_max_turns", "is_error": true, "num_turns": 4, "terminal_reason": '
           '"max_turns", "stop_reason": "tool_use", "errors": ["Reached maximum number of turns (3)"]}')


def _faux_claude(tmp_path, monkeypatch, sortie, code):
    binaire = tmp_path / "bin" / "claude"
    binaire.parent.mkdir(exist_ok=True)
    (tmp_path / "sortie").write_text(sortie, encoding="utf-8")
    binaire.write_text('#!/bin/sh\nprintf "%%s\\n" "$@" > "%s/args"\ncat "%s/sortie"\nexit %d\n' % (tmp_path, tmp_path, code))
    binaire.chmod(0o755)
    monkeypatch.setenv("PATH", "%s:%s" % (binaire.parent, os.environ["PATH"]))
    monkeypatch.setenv("HOME", str(tmp_path))
    note = tmp_path / "langfuse.md"
    note.write_text("suite", encoding="utf-8")
    return str(note)


def test_session_lancee_avec_plafond_de_tours_et_sans_sous_agent(tmp_path, monkeypatch):
    note = _faux_claude(tmp_path, monkeypatch, PLAFOND, 1)
    # au plafond : fin normale, module à reprendre
    assert _module()["relancer"]("langfuse", note, 0) == ("", True)
    args = (tmp_path / "args").read_text(encoding="utf-8")
    assert "\n--max-turns\n30\n" in args and "\n--disallowedTools\nAgent,Workflow\n" in args
    assert "« Relais: langfuse »" in args and "coupée net après 30 tours" in args


def test_vraie_erreur_reste_une_erreur(tmp_path, monkeypatch):
    note = _faux_claude(tmp_path, monkeypatch, '{"subtype": "error_during_execution", "is_error": true}', 1)
    fin, coupe = _module()["relancer"]("langfuse", note, 0)
    assert "erreur" in fin and coupe is False


def test_etat_illisible_aucun_relais(tmp_path, monkeypatch):
    nomad = tmp_path / "nomad"
    monkeypatch.setenv("PATH", "%s:%s" % (tmp_path, os.environ["PATH"]))
    nomad.write_text('#!/bin/sh\necho "Variable not found" >&2\nexit 1\n')
    nomad.chmod(0o755)
    assert _module()["lire_etat"]() == {}
    nomad.write_text('#!/bin/sh\necho "Error retrieving variable: connection refused" >&2\nexit 1\n')
    with pytest.raises(SystemExit):
        _module()["lire_etat"]()


def test_six_relais_par_jour_puis_nouveau_jour():
    r = _module()
    e = {"jour": "2026-12-21", "compte": 6, "modules": {}}
    note = ("x", "/n/x.md", _t(21, 14), "y")
    a, _, raison, e = r["decider"](e, [note], _t(21, 14, 30), _aucun)
    assert a == "arret" and "6 relais" in raison
    assert r["decider"](e, [note], _t(21, 15), _aucun)[0] == "rien"
    a, _, _, e = r["decider"](e, [("x", "/n/x.md", _t(22, 1), "y")], _t(22, 1, 30), _aucun)
    assert a == "relancer" and e["compte"] == 1 and e["jour"] == "2026-12-22"


def test_erreur_ou_limite_arrete_la_nuit():
    r = _module()
    assert r["juger"](0, '{"result": "fini", "is_error": false}') == ""
    assert "limite" in r["juger"](1, '{"result": "Claude usage limit reached", "is_error": true}')
    assert "erreur" in r["juger"](1, "pas du json")
    assert "erreur" in r["juger"](1, "[]")
    assert r["decider"]({"jour": "2026-12-20", "compte": 1, "arret": "erreur", "modules": {}},
                        [("x", "/n/x.md", _t(20, 22), "y")], _t(20, 22, 30), _aucun)[0] == "rien"


def test_avis_ntfy_par_alertmanager_et_route_sans_hermes():
    s = _script()
    assert "http://127.0.0.1:9093/api/v2/alerts" in s and 'alertname="RelaisSession"' in s
    am = open(os.path.join(RACINE, "roles/verite/templates/alertmanager.yml.j2"), encoding="utf-8").read()
    i = am.index("alertname=\"RelaisSession\"")
    assert i < am.index("receiver: hermes\n      continue: true")


def test_sonde_gatus():
    g = open(os.path.join(RACINE, "roles/gatus_preuves/templates/56-modules.yaml.j2"), encoding="utf-8").read()
    assert "name: relayeur" in g and "/v1/var/nomad/jobs/relayeur/etat" in g and "[BODY].Items.ok == true" in g
