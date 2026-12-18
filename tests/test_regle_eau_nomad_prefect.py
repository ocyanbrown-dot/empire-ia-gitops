"""[R-10] (Ocyan 18/12 18:15Z et 18:16Z) : l'eau = Nomad (répartition de charge) ; Prefect = orchestration. Depuis
[R-18] (Ocyan 18/12 21:51Z, « parfait » aux workers Prefect lancés comme jobs Nomad), un job Nomad peut lancer un
worker Prefect, mais sans machine imposée : ni contrainte sur le nom ou l'appareil, ni groupe de machines à part.
Rouge avant le changement : le test refusait tout worker Prefect dans Nomad."""
import os
import shutil

from conftest import RACINE

WORKER = 'job "w" {\n%s  group "g" { task "t" { config { command = "prefect" args = ["worker", "start"] } } }\n}\n'


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "nomad"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def test_eau_nomad_prefect(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["eau_nomad_prefect"](RACINE) == []

    copie = _copie(tmp_path / "a")
    (copie / "nomad/jobs/w.nomad.hcl").write_text(WORKER % "", encoding="utf-8")
    assert regles.TESTS["eau_nomad_prefect"](str(copie)) == []

    copie = _copie(tmp_path / "b")
    impose = '  constraint {\n    attribute = "${node.unique.name}"\n    value = "tour"\n  }\n'
    (copie / "nomad/jobs/w.nomad.hcl").write_text(WORKER % impose, encoding="utf-8")
    assert any("machine imposée" in f for f in regles.TESTS["eau_nomad_prefect"](str(copie)))

    copie = _copie(tmp_path / "c")
    (copie / "nomad/jobs/w.nomad.hcl").write_text(WORKER % '  node_pool = "portable"\n', encoding="utf-8")
    assert any("machine imposée" in f for f in regles.TESTS["eau_nomad_prefect"](str(copie)))

    copie = _copie(tmp_path / "d")
    f = copie / "docs/RAPPELS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("21:51Z", "21:00Z"), encoding="utf-8")
    assert any("21:51Z" in x for x in regles.TESTS["eau_nomad_prefect"](str(copie)))
