"""Issue #876 (30/12) : une fiche docs/erreurs_connues/ changée rejouait tous les rôles qui citent ce dossier.

#922 ne touchait que production_flux et sa fiche : 15 rôles rejoués, dont portable_windows (206 s), passage de 611 s.
"""
import os
import subprocess
import sys

from conftest import RACINE

sys.path.insert(0, os.path.join(RACINE, "roles/ansible_pull/files"))
import roles_a_jouer  # noqa: E402


def test_une_fiche_d_erreurs_ne_rejoue_que_le_role_change(tmp_path):
    d = str(tmp_path)

    def git(*a):
        return subprocess.run(["git", "-C", d, "-c", "user.name=essai", "-c", "user.email=essai@local"] + list(a),
                              check=True, capture_output=True, text=True).stdout.strip()

    def ecrire(chemin, texte):
        f = tmp_path / chemin
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")

    ecrire("roles/ra/tasks/main.yml", "- debug: msg=1\n")
    ecrire("roles/rb/tasks/main.yml", "# voir docs/erreurs_connues/rb.md\n- debug: msg=1\n")
    ecrire("docs/erreurs_connues/ra.md", "x\n")
    ecrire("site.yml", "- name: Un\n  hosts: vps\n  roles:\n    - role: ra\n    - role: rb\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "avant")
    avant = git("rev-parse", "HEAD")
    ecrire("roles/ra/tasks/main.yml", "- debug: msg=2\n")
    ecrire("docs/erreurs_connues/ra.md", "y\n")
    git("commit", "-qam", "apres")
    assert roles_a_jouer.roles_a_jouer(d, avant, "Un", ["ra", "rb"]) == ["ra"]
