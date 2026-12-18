"""[R-18] point 3 (Ocyan 18/12 21:51Z, « parfait ») : les workers Prefect tournent comme jobs Nomad, un par machine,
sans machine imposée. Le job nomad/jobs/prefect-worker.nomad.hcl est de type system (Nomad en pose un sur chaque
machine du groupe « default », la nouvelle comprise), écoute la file commune du pool eau, n'est posé que là où le client
annonce sa file Prefect (meta prefect_file « is_set » : jamais un worker sans file ni limite avant que la meta arrive),
et n'est soumis que par un seul chemin : le play « Jobs Nomad » du VPS (tout fichier de nomad/jobs), pas une seconde
fois par le rôle nomad. Une contrainte qui vise une machine est refusée ; lire le nom de la machine pour nommer le
worker ne l'est pas."""
import os
import shutil

from conftest import RACINE

JOB = "nomad/jobs/prefect-worker.nomad.hcl"


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "roles", "ci", "nomad"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    shutil.copy(os.path.join(RACINE, "site.yml"), copie / "site.yml")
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
    _changer(copie, "site.yml", "/nomad/jobs/*.nomad.hcl", "/nomad/brouillons/*.nomad.hcl")
    assert any("Jobs Nomad" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "b2")
    p = copie / "roles/nomad/tasks/main.yml"
    p.write_text(p.read_text(encoding="utf-8") + "\n- name: x\n  ansible.builtin.command: nomad job run -detach x\n",
                 encoding="utf-8")
    assert any("deux chemins" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "b3")
    _changer(copie, JOB, 'operator  = "is_set"', 'operator  = "!="')
    assert any("is_set" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "c")
    _changer(copie, JOB, '"--work-queue", "commun"', '"--work-queue", "autre"')
    assert any("commun" in x for x in regles.TESTS["workers_prefect_nomad"](str(copie)))

    copie = _copie(tmp_path / "d")
    _changer(copie, JOB, "  group ", '  constraint {\n    attribute = "${meta.appareil}"\n    value     = "tour"\n  }\n'
             "  group ")
    assert any("machine imposée" in x for x in regles.TESTS["eau_nomad_prefect"](str(copie)))
