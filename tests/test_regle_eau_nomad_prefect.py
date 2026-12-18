"""[R-10] (Ocyan 18/12 18:15Z et 18:16Z) : l'eau = Nomad (répartition de charge) ; Prefect = orchestration. Le test
statique eau_nomad_prefect de ci/regles/regles.py existe, passe sur le dépôt et refuse un job Nomad qui lance un
worker Prefect. Rouge sur main : ni le test ni la règle n'existent."""
import os
import shutil

from conftest import RACINE


def test_eau_nomad_prefect(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "eau_nomad_prefect" in regles.TESTS
    assert regles.TESTS["eau_nomad_prefect"](RACINE) == []
    copie = tmp_path / "depot"
    for d in ("docs", "nomad"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    (copie / "nomad/jobs/w.nomad.hcl").write_text('task "t" { config { command = "prefect" args = ["worker", "start"] } }\n')
    fautes = regles.TESTS["eau_nomad_prefect"](str(copie))
    assert any("lance un worker Prefect dans Nomad" in f for f in fautes)
