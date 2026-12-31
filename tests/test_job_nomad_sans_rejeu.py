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


def _depot(tmp_path):
    """Petit dépôt Git jetable : renvoie (chemin, git, ecrire)."""
    d = str(tmp_path)

    def git(*a):
        return subprocess.run(["git", "-C", d, "-c", "user.name=essai", "-c", "user.email=essai@local"] + list(a),
                              check=True, capture_output=True, text=True).stdout.strip()

    def ecrire(chemin, texte):
        f = tmp_path / chemin
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")

    return d, git, ecrire


def test_un_script_de_canari_repose_sa_variable(tmp_path):
    """Faux « déployé » (31/12) : un commit qui ne touche QUE le script d'une sonde canari (roles/verite/files) doit

    rejouer les tâches propres du play « Jobs Nomad » qui l'importent (jeton), pour re-poser la variable Nomad ;
    sinon le job tourne l'ancien script. Avant le correctif : le play était sauté, la variable restait périmée."""
    d, git, ecrire = _depot(tmp_path)
    ecrire("roles/verite/files/libx_canari.py", "print('canari 128')\n")
    ecrire("taches/libx_jeton.yml",
           "---\n- name: libx, variable Nomad de la sonde posée seulement si elle a changé\n"
           "  ansible.builtin.uri:\n    url: \"http://x:4646/v1/var/nomad/jobs/canari-libx\"\n    method: PUT\n"
           "  vars:\n    libx_items:\n"
           "      script: \"{{ lookup('ansible.builtin.file', playbook_dir ~ '/roles/verite/files/libx_canari.py') }}\"\n"
           "  delegate_to: localhost\n")
    ecrire("site.yml",
           "- name: Jobs Nomad\n  hosts: vps\n  tasks:\n"
           "    - name: libx, script et jeton rangés dans la variable Nomad du job\n"
           "      ansible.builtin.import_tasks: taches/libx_jeton.yml\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "avant")
    avant = git("rev-parse", "HEAD")
    ecrire("roles/verite/files/libx_canari.py", "print('canari 128')\n# ajustement\n")
    git("commit", "-qam", "apres")
    assert roles_a_jouer.roles_a_jouer(d, avant, "Jobs Nomad", []) == [roles_a_jouer.MARQUE_TACHES]


def test_le_harnais_de_passage_n_est_pas_une_lecture(tmp_path):
    """taches/passage_debut.yml LANCE roles_a_jouer.py (il le nomme) : s'il comptait comme une lecture du play, tout

    play dépendrait de ce fichier-ci et serait rejoué dès qu'on le corrige. Il est exclu : toucher le seul
    roles_a_jouer.py ne rejoue pas les tâches d'un play par le simple fait qu'il importe passage_debut."""
    d, git, ecrire = _depot(tmp_path)
    ecrire("roles/ansible_pull/files/roles_a_jouer.py", "print('gate')\n")
    ecrire("taches/passage_debut.yml",
           "---\n- name: Rôles de ce play que le commit touche\n  ansible.builtin.command:\n"
           "    argv: \"{{ [ansible_playbook_python, playbook_dir ~ '/roles/ansible_pull/files/roles_a_jouer.py'] }}\"\n"
           "  delegate_to: localhost\n")
    ecrire("site.yml",
           "- name: Jobs Nomad\n  hosts: vps\n  pre_tasks:\n"
           "    - name: Ce commit touche-t-il ce play ?\n      ansible.builtin.import_tasks: taches/passage_debut.yml\n"
           "  tasks:\n    - name: un vrai job\n      ansible.builtin.command: nomad job status\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "avant")
    avant = git("rev-parse", "HEAD")
    ecrire("roles/ansible_pull/files/roles_a_jouer.py", "print('gate')\n# corrigé\n")
    git("commit", "-qam", "apres")
    assert roles_a_jouer.roles_a_jouer(d, avant, "Jobs Nomad", []) == []
