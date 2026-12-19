"""18/12 18:55 ET, Ocyan : « avec le module qui connait tous les issues… on l'aurait vue venir ». La panne Windows de
l'agent Nomad du portable (« No default interface found with matching IP ») est une issue connue de hashicorp/nomad
(#5298, #26071), mais docs/erreurs_connues/ n'avait que MODELE.md : rien n'a été lu d'avance ([R-15]).
Garde : une PR qui touche roles/<rôle>/ est rouge si docs/erreurs_connues/<rôle>.md est absent ou sans aucune panne
remplie. Appelée par ci/molecule_lots.sh (job 2a, seul job qui a la différence exacte avec main)."""
import os
import subprocess

from conftest import RACINE

S = os.path.join(RACINE, "ci", "pannes_connues.py")


def _lance(changes, racine=RACINE):
    return subprocess.run(["python3", S, racine], input="\n".join(changes) + "\n", capture_output=True, text=True)


def test_role_sans_pannes_connues_rouge(tmp_path):
    (tmp_path / "docs/erreurs_connues").mkdir(parents=True)
    for r in ("absent", "vide"):
        (tmp_path / "roles" / r / "tasks").mkdir(parents=True)
    (tmp_path / "docs/erreurs_connues/vide.md").write_text("| # | panne connue |\n|---|---|\n| 1 | | |\n")
    r = _lance(["roles/absent/tasks/main.yml"], str(tmp_path))
    assert r.returncode == 1 and "absent" in r.stdout
    r = _lance(["roles/vide/tasks/main.yml"], str(tmp_path))
    assert r.returncode == 1 and "vide" in r.stdout


def test_role_avec_pannes_connues_vert():
    assert _lance(["roles/nomad/tasks/main.yml", "roles/portable_windows/templates/nomad.hcl.j2"]).returncode == 0


def test_fichier_hors_role_ignore():
    assert _lance(["docs/PLAN_PRODUCTION.md", "site.yml"]).returncode == 0


def test_appelee_par_le_job_qui_a_la_difference():
    assert "ci/pannes_connues.py" in open(os.path.join(RACINE, "ci/molecule_lots.sh"), encoding="utf-8").read()
