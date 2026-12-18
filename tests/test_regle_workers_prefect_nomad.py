"""[R-18] point 3 (Ocyan 18/12 21:51Z, « parfait ») : les workers Prefect tournent comme jobs Nomad, un par machine,
sans machine imposée. Le job nomad/jobs/prefect-worker.nomad.hcl est de type system (Nomad en pose un sur chaque
machine du groupe « default », la nouvelle comprise), écoute la file commune du pool eau, et le rôle nomad le lance
lui-même sur le serveur (nomad job plan puis nomad job run). Une contrainte qui vise une machine est refusée ; lire le
nom de la machine pour nommer le worker ne l'est pas. Rouge sur main : le job n'est qu'un brouillon, jamais lancé."""
import os
import shutil

from conftest import RACINE

JOB = "nomad/jobs/prefect-worker.nomad.hcl"


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "roles", "ci", "nomad"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def _changer(copie, chemin, avant, apres):
    p = copie / chemin
    t = p.read_text(encoding="utf-8")
    assert avant in t
    p.write_text(t.replace(avant, apres, 1), encoding="utf-8")


def test_workers_prefect_nomad(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["workers_prefect_nomad"](RACINE) == []
    assert regles.TESTS["eau_nomad_prefect"](RACINE) == []

    copie = _copie(tmp_path / "a")
    _changer(copie, JOB, 'type        = "system"', 'type        = "service"')
    assert any("system" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "b")
    _changer(copie, "roles/nomad/tasks/main.yml", "nomad job run -detach", "nomad job validate")
    assert any("job run" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "c")
    _changer(copie, JOB, '"--work-queue", "commun"', '"--work-queue", "autre"')
    assert any("commun" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "d")
    _changer(copie, JOB, "  group ", '  constraint {\n    attribute = "${meta.appareil}"\n    value     = "tour"\n  }\n'
             "  group ")
    assert any("machine imposée" in x for x in regles.TESTS["eau_nomad_prefect"](str(copie)))
