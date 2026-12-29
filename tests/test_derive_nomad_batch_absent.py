"""29/12, NomadSpecDerive en feu sans fin : honcho-mcp-image (batch ponctuel) avait fini, Nomad l'avait nettoyé, et le
relevé comptait le job entier comme ajouté, donc en dérive. Le vrai derive.py du job est joué ici avec un faux nomad."""
import os
import re
import subprocess
import types

from conftest import RACINE

AJOUT = '+ Job: "x"\n+ AllAtOnce: "false"\n+ Task Group: "g" (1 create)\n\nScheduler dry-run:\n- All tasks allocated.\n'
MODIF = '+/- Job: "x"\n+/- Task Group: "g"\n  +/- Task: "t"\n    +/- CPU: "100" => "200"\n\nScheduler dry-run:\n'
BATCH = 'job "x" {\n  type        = "batch"\n}\n'
PERIODIQUE = 'job "x" {\n  type        = "batch"\n  periodic {\n  }\n}\n'
SERVICE = 'job "x" {\n  type        = "service"\n}\n'


def _releve(tmp_path, monkeypatch, spec, plan):
    hcl = open(os.path.join(RACINE, "nomad/jobs/derive-nomad.nomad.hcl"), encoding="utf-8").read()
    code = re.search(r"<<EOP\n(.*?)\nEOP\n", hcl, re.S).group(1)
    sortie = tmp_path / "derive.prom"
    code = re.sub(r'^REPO = .*$', lambda _: "REPO = %r" % str(tmp_path), code, flags=re.M)
    code = re.sub(r'^OUT = .*$', lambda _: "OUT = %r" % str(sortie), code, flags=re.M)
    (tmp_path / "x.nomad.hcl").write_text(spec, encoding="utf-8")
    monkeypatch.setattr(subprocess, "run",
                        lambda *a, **k: types.SimpleNamespace(returncode=1, stdout=plan.encode("utf-8")))
    exec(compile(code, "derive.py", "exec"), {"__name__": "__main__"})
    lignes = [l.split() for l in sortie.read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    return {nom: int(valeur) for nom, valeur in lignes}


def test_batch_ponctuel_nettoye_pas_une_derive(tmp_path, monkeypatch):
    r = _releve(tmp_path, monkeypatch, BATCH, AJOUT)
    assert r["empire_nomad_derive_total"] == 0
    assert r["empire_nomad_derive_absent"] == 1


def test_batch_encore_connu_mais_modifie_reste_une_derive(tmp_path, monkeypatch):
    assert _releve(tmp_path, monkeypatch, BATCH, MODIF)["empire_nomad_derive_total"] == 1


def test_service_absent_reste_une_derive(tmp_path, monkeypatch):
    assert _releve(tmp_path, monkeypatch, SERVICE, AJOUT)["empire_nomad_derive_total"] == 1


def test_periodique_absent_reste_une_derive(tmp_path, monkeypatch):
    assert _releve(tmp_path, monkeypatch, PERIODIQUE, AJOUT)["empire_nomad_derive_total"] == 1
