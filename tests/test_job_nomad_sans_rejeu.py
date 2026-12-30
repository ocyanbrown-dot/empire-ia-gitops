"""Issue #876 (30/12) : un job Nomad changé rejouait tous les rôles qui citent un autre job de nomad/jobs/.

#928 ne changeait que deux jobs et une note : passage de 650 s pour 5 min permises.
"""
import os
import subprocess
import sys

from conftest import RACINE

sys.path.insert(0, os.path.join(RACINE, "roles/ansible_pull/files"))
import roles_a_jouer  # noqa: E402


def test_un_job_change_ne_rejoue_que_les_roles_qui_le_lisent(tmp_path):
    d = str(tmp_path)

    def git(*a):
        return subprocess.run(["git", "-C", d, "-c", "user.name=essai", "-c", "user.email=essai@local"] + list(a),
                              check=True, capture_output=True, text=True).stdout.strip()

    def ecrire(chemin, texte):
        f = tmp_path / chemin
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")

    roles = {
        "autre_job": "# job Nomad nomad/jobs/autre.nomad.hcl (19/12)\n",
        "variable": "v: nomad/jobs/prefect-worker/linux/prefect\n",
        "adresse": "url: https://releases.hashicorp.com/nomad/{{ v }}/nomad.zip\n",  # portable_windows
        # 30/12 : #943 ne changeait que canari-relance.nomad.hcl et rejouait 5 rôles, dont ceux de ces formes (356 s).
        "commentaire": "# services enregistrés par nomad/jobs/*.hcl\nv: 1  # voir nomad/jobs/ : jobs\n",  # gatus_preuves
        "motif_autre": "v: nomad/jobs/verite-*.nomad.hcl\n",  # verite
        "variable_url": "url: '{{ n }}/v1/var/nomad/jobs/{{ job }}'\n",  # passage_litellm, graphiti_tour
        "variable_path": "Path: 'nomad/jobs/{{ item.item.job }}'\n",
        "ce_job": "src: '{{ playbook_dir }}/nomad/jobs/change.nomad.hcl'\n",
        "motif": "f: \"{{ query('fileglob', playbook_dir ~ '/nomad/jobs/*.nomad.hcl') }}\"\n",
        "jinja": "src: 'nomad/jobs/{{ item }}.nomad.hcl'\n",
        "dossier": "src: 'nomad/jobs/'\n",
    }
    for nom, texte in roles.items():
        ecrire("roles/%s/tasks/main.yml" % nom, texte)
    ecrire("nomad/jobs/change.nomad.hcl", "x\n")
    ecrire("nomad/jobs/autre.nomad.hcl", "x\n")
    ecrire("site.yml", "- name: Un\n  hosts: vps\n  roles:\n" + "".join("    - role: %s\n" % r for r in roles)
           + "- name: Jobs\n  hosts: vps\n  tasks:\n    - command: nomad job run nomad/jobs/change.nomad.hcl\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "avant")
    avant = git("rev-parse", "HEAD")
    ecrire("nomad/jobs/change.nomad.hcl", "y\n")
    git("commit", "-qam", "apres")
    assert roles_a_jouer.roles_a_jouer(d, avant, "Un", list(roles)) == ["ce_job", "motif", "jinja", "dossier"]
    assert roles_a_jouer.roles_a_jouer(d, avant, "Jobs", []) == [roles_a_jouer.MARQUE_TACHES]


def test_ansible_pull_ne_se_rejoue_pas_pour_un_job():
    """roles_a_jouer.py vit dans un rôle : le nom du dossier écrit dans son code le faisait passer pour un lecteur."""
    texte = roles_a_jouer.texte_dossier(RACINE, "roles/ansible_pull")
    assert not roles_a_jouer.lit_job(texte, "nomad/jobs/canari-relance.nomad.hcl")
