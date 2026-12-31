"""31/12 (#980) : le script d'un canari, rangé dans un rôle, est posé par les tâches propres du play « Jobs Nomad ».

Son correctif était dit appliqué, mais ces tâches n'étaient pas rejouées : l'ancien script tournait encore.
"""
import os
import subprocess
import sys

from conftest import RACINE

sys.path.insert(0, os.path.join(RACINE, "roles/ansible_pull/files"))
import roles_a_jouer  # noqa: E402


def test_script_lu_par_une_tache_importee_rejoue_les_taches_du_play(tmp_path):
    d = str(tmp_path)

    def git(*a):
        return subprocess.run(["git", "-C", d, "-c", "user.name=essai", "-c", "user.email=essai@local"] + list(a),
                              check=True, capture_output=True, text=True).stdout.strip()

    def ecrire(chemin, texte):
        f = tmp_path / chemin
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")

    ecrire("roles/ra/files/canari.py", "1\n")
    ecrire("roles/ra/files/autre.py", "1\n")
    ecrire("taches/canari.yml", "# roles/ra/files/autre.py\n- debug: msg=\"{{ lookup('file', playbook_dir ~ '/roles/ra/files/canari.py') }}\"\n")
    ecrire("site.yml", "- name: Jobs\n  hosts: tour\n  tasks:\n    - name: pose\n      ansible.builtin.import_tasks: taches/canari.yml\n"
                       "\n- name: Un\n  hosts: vps\n  roles:\n    - role: ra\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "avant")
    avant = git("rev-parse", "HEAD")
    ecrire("roles/ra/files/autre.py", "2\n")
    git("commit", "-qam", "autre")
    assert roles_a_jouer.roles_a_jouer(d, avant, "Jobs", []) == []
    ecrire("roles/ra/files/canari.py", "2\n")
    git("commit", "-qam", "canari")
    assert roles_a_jouer.roles_a_jouer(d, avant, "Jobs", []) == [roles_a_jouer.MARQUE_TACHES]
    assert roles_a_jouer.roles_a_jouer(d, avant, "Un", ["ra"]) == ["ra"]
