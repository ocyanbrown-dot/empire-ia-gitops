"""[F-25] / [R-21] (Ocyan 19/12 02:23Z, 02:24Z, 02:27Z) : fin du « 1 par 1 », Nomad répartit tout le travail (aucune
contrainte de job sans sa raison écrite), 0 passe GitOps en échec sur 10 avec la base d'erreurs connues lue avant chaque
changement. Rouge sur main : ni la règle ni son test n'existent."""
import os
import shutil

from conftest import RACINE


def test_parallele_systeme(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["parallele_systeme"](RACINE) == []
    copie = tmp_path / "depot"
    for d in ("docs", "ci", "nomad"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    job = copie / "nomad/jobs/autoscaler.nomad.hcl"
    job.write_text(job.read_text(encoding="utf-8").replace("# contrainte : classe", "# classe"), encoding="utf-8")
    assert any("contrainte de job sans sa raison" in f for f in regles.TESTS["parallele_systeme"](str(copie)))
    p = copie / "docs/FOCUS.md"
    p.write_text(p.read_text(encoding="utf-8").replace("c'est fini le 1 par 1", "un module à la fois"), encoding="utf-8")
    assert any("c'est fini le 1 par 1" in f for f in regles.TESTS["parallele_systeme"](str(copie)))


def test_tout_lance_par_nomad(charger, tmp_path):
    """Ocyan 19/12 02:34Z : « tout ce qu'on lance en ce moment doit être lancé à partir de Nomad parce que c'est lui
    qui dirige » ; Hermes compris (RAPPELS.md est écrit dans son SOUL.md, [R-00])."""
    regles = charger("ci/regles/regles.py")
    copie = tmp_path / "depot"
    for d in ("docs", "ci", "nomad"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    p = copie / "docs/RAPPELS.md"
    p.write_text(p.read_text(encoding="utf-8").replace("Hermes aussi : tout ce qu'il lance passe par Nomad", "Hermes"),
                 encoding="utf-8")
    assert any("Hermes ne passe pas par Nomad" in f for f in regles.TESTS["parallele_systeme"](str(copie)))
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("c'est lui qui dirige", "il aide"), encoding="utf-8")
    assert any("c'est lui qui dirige" in x for x in regles.TESTS["parallele_systeme"](str(copie)))
